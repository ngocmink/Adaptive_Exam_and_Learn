import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import FavoriteMaterial, Lesson, LessonMaterial, Material, Subject, User

FAVORITES = '/api/favorites/materials'


def _favorite_count(**filters):
    stmt = select(func.count()).select_from(FavoriteMaterial)
    for column, value in filters.items():
        stmt = stmt.where(getattr(FavoriteMaterial, column) == value)
    return db.session.scalar(stmt)


def _login_user(client, user):
    with client.session_transaction() as session:
        session.clear()
        session['user_id'] = user.id
    return client


@pytest.fixture
def catalog(app, demo):
    """Demo subject/material plus a second subject and three extra materials."""
    demo_subject = db.session.scalar(select(Subject))
    demo_material = db.session.scalar(select(Material))
    demo_material.difficulty = 2
    other_subject = Subject(code='FAV-PHYS', name='Favorite Physics')
    db.session.add(other_subject)
    db.session.flush()
    calculus = Material(subject_id=demo_subject.id, title='Giải tích cơ bản',
                        file_url='pdf/a.pdf', difficulty=5)
    algebra = Material(subject_id=demo_subject.id, title='Algebra drills',
                       file_url='pdf/b.pdf', difficulty=7)
    optics = Material(subject_id=other_subject.id, title='Optics notes',
                      file_url='pdf/c.pdf', difficulty=5)
    db.session.add_all([calculus, algebra, optics])
    db.session.flush()
    lesson = Lesson(subject_id=demo_subject.id, code='FAV-L1', title='Favorite lesson',
                    status='published')
    db.session.add(lesson)
    db.session.flush()
    db.session.add(LessonMaterial.link(lesson, algebra))
    db.session.commit()
    return {'demo': demo_material, 'calculus': calculus, 'algebra': algebra, 'optics': optics,
            'subject': demo_subject, 'other_subject': other_subject, 'lesson': lesson}


@pytest.fixture
def second_student(app, demo):
    user = User(email='second-student@example.test', full_name='Second Student', role='student')
    user.set_password('second-student-password-123')
    db.session.add(user)
    db.session.commit()
    return user


def _favorite(user, material):
    db.session.add(FavoriteMaterial(user_id=user.id, material_id=material.id))
    db.session.commit()


def _listed_ids(response):
    assert response.status_code == 200
    return [item['id'] for item in response.json['data']]


# --- Access control ---------------------------------------------------------

@pytest.mark.parametrize('method', ['get', 'post', 'delete'])
def test_anonymous_cannot_use_favorites(client, catalog, method):
    url = FAVORITES if method == 'get' else f"{FAVORITES}/{catalog['demo'].id}"
    response = getattr(client, method)(url)
    assert response.status_code == 401
    assert response.json['success'] is False
    assert _favorite_count() == 0


@pytest.mark.parametrize('role', ['teacher', 'admin'])
@pytest.mark.parametrize('method', ['get', 'post', 'delete'])
def test_staff_cannot_use_favorites(login_as, catalog, role, method):
    client = login_as(role)
    url = FAVORITES if method == 'get' else f"{FAVORITES}/{catalog['demo'].id}"
    response = getattr(client, method)(url)
    assert response.status_code == 403
    assert response.json['success'] is False
    assert _favorite_count() == 0


def test_staff_cannot_delete_a_students_favorite(login_as, catalog, student_user):
    _favorite(student_user, catalog['demo'])
    assert login_as('teacher').delete(f"{FAVORITES}/{catalog['demo'].id}").status_code == 403
    assert _favorite_count(user_id=student_user.id) == 1


# --- Add / remove -----------------------------------------------------------

def test_student_can_add_favorite(login_as, catalog, student_user):
    response = login_as('student').post(f"{FAVORITES}/{catalog['demo'].id}")
    assert response.status_code == 200
    assert response.json['success'] is True
    assert response.json['data'] == {'material_id': catalog['demo'].id, 'is_favorite': True}
    assert _favorite_count(user_id=student_user.id, material_id=catalog['demo'].id) == 1


def test_adding_twice_does_not_duplicate(login_as, catalog, student_user):
    client = login_as('student')
    first = client.post(f"{FAVORITES}/{catalog['demo'].id}")
    second = client.post(f"{FAVORITES}/{catalog['demo'].id}")
    assert first.status_code == second.status_code == 200
    assert second.json['success'] is True
    assert _favorite_count(user_id=student_user.id) == 1


def test_student_can_remove_favorite(login_as, catalog, student_user):
    _favorite(student_user, catalog['demo'])
    response = login_as('student').delete(f"{FAVORITES}/{catalog['demo'].id}")
    assert response.status_code == 200
    assert response.json['data'] == {'material_id': catalog['demo'].id, 'is_favorite': False}
    assert _favorite_count() == 0


def test_removing_twice_still_succeeds(login_as, catalog, student_user):
    _favorite(student_user, catalog['demo'])
    client = login_as('student')
    assert client.delete(f"{FAVORITES}/{catalog['demo'].id}").status_code == 200
    again = client.delete(f"{FAVORITES}/{catalog['demo'].id}")
    assert again.status_code == 200
    assert again.json['success'] is True


def test_removing_never_favorited_material_succeeds(login_as, catalog):
    assert login_as('student').delete(f"{FAVORITES}/{catalog['optics'].id}").status_code == 200
    assert login_as('student').delete(f'{FAVORITES}/999999').status_code == 200


def test_user_cannot_remove_another_users_favorite(client, catalog, student_user, second_student):
    _favorite(student_user, catalog['demo'])
    _favorite(second_student, catalog['demo'])
    _login_user(client, second_student)
    assert client.delete(f"{FAVORITES}/{catalog['demo'].id}").status_code == 200
    assert _favorite_count(user_id=second_student.id) == 0
    assert _favorite_count(user_id=student_user.id, material_id=catalog['demo'].id) == 1


def test_same_material_can_be_favorited_by_two_users(client, catalog, student_user, second_student):
    for user in (student_user, second_student):
        _login_user(client, user)
        assert client.post(f"{FAVORITES}/{catalog['demo'].id}").status_code == 200
    assert _favorite_count(material_id=catalog['demo'].id) == 2


@pytest.mark.parametrize('target', ['missing', 'material', 'subject'])
def test_cannot_favorite_unavailable_material(login_as, catalog, target):
    material_id = 999999
    if target == 'material':
        catalog['calculus'].is_active = False
        material_id = catalog['calculus'].id
    elif target == 'subject':
        catalog['other_subject'].is_active = False
        material_id = catalog['optics'].id
    db.session.commit()
    response = login_as('student').post(f'{FAVORITES}/{material_id}')
    assert response.status_code == 404
    assert response.json['success'] is False
    assert _favorite_count() == 0


# --- Listing ----------------------------------------------------------------

def test_list_contains_only_current_users_favorites(client, catalog, student_user, second_student):
    _favorite(student_user, catalog['demo'])
    _favorite(student_user, catalog['calculus'])
    _favorite(second_student, catalog['optics'])
    body = _login_user(client, student_user).get(FAVORITES).json
    assert body['success'] is True
    assert sorted(item['id'] for item in body['data']) == sorted([catalog['demo'].id, catalog['calculus'].id])
    assert all(item['is_favorite'] is True for item in body['data'])
    assert body['pagination']['total_records'] == 2
    assert _listed_ids(_login_user(client, second_student).get(FAVORITES)) == [catalog['optics'].id]


def test_list_is_empty_without_favorites(login_as, catalog):
    body = login_as('student').get(FAVORITES).json
    assert body['data'] == []
    assert body['pagination']['total_records'] == 0


def test_list_uses_same_item_shape_as_materials_api(login_as, catalog, student_user):
    _favorite(student_user, catalog['demo'])
    client = login_as('student')
    favorite = client.get(FAVORITES).json['data'][0]
    listed = next(item for item in client.get('/api/materials').json['data']
                  if item['id'] == catalog['demo'].id)
    assert favorite == listed


def test_list_search_filters_and_pagination(login_as, catalog, student_user):
    for key in ('demo', 'calculus', 'algebra', 'optics'):
        _favorite(student_user, catalog[key])
    client = login_as('student')

    # Accent-insensitive search; wildcard characters are literal.
    assert _listed_ids(client.get(FAVORITES + '?search=giai%20tich')) == [catalog['calculus'].id]
    assert _listed_ids(client.get(FAVORITES + '?search=%25')) == []

    assert sorted(_listed_ids(client.get(f"{FAVORITES}?subject_id={catalog['other_subject'].id}"))) == [catalog['optics'].id]
    assert _listed_ids(client.get(f"{FAVORITES}?lesson_id={catalog['lesson'].id}")) == [catalog['algebra'].id]
    assert _listed_ids(client.get(FAVORITES + '?difficulty=7')) == [catalog['algebra'].id]

    first = client.get(FAVORITES + '?limit=3').json
    second = client.get(FAVORITES + '?limit=3&page=2').json
    assert first['pagination'] == {'page': 1, 'limit': 3, 'total_records': 4, 'total_pages': 2}
    assert len(first['data']) == 3 and len(second['data']) == 1
    assert not {item['id'] for item in first['data']} & {item['id'] for item in second['data']}


@pytest.mark.parametrize('query', ['page=0', 'limit=101', 'subject_id=x', 'lesson_id=x', 'difficulty=unknown'])
def test_list_rejects_bad_filters(login_as, catalog, query):
    response = login_as('student').get(f'{FAVORITES}?{query}')
    assert response.status_code == 400
    assert response.json['success'] is False


@pytest.mark.parametrize('target', ['material', 'subject'])
def test_inactive_items_are_hidden_but_kept(login_as, catalog, student_user, target):
    _favorite(student_user, catalog['optics'])
    client = login_as('student')
    assert _listed_ids(client.get(FAVORITES)) == [catalog['optics'].id]

    if target == 'material':
        catalog['optics'].is_active = False
    else:
        catalog['other_subject'].is_active = False
    db.session.commit()
    assert _listed_ids(client.get(FAVORITES)) == []
    assert _favorite_count(user_id=student_user.id) == 1

    if target == 'material':
        catalog['optics'].is_active = True
    else:
        catalog['other_subject'].is_active = True
    db.session.commit()
    assert _listed_ids(client.get(FAVORITES)) == [catalog['optics'].id]


# --- is_favorite on GET /api/materials --------------------------------------

def _favorite_flags(response):
    assert response.status_code == 200
    return {item['id']: item['is_favorite'] for item in response.json['data']}


def test_materials_api_reports_is_favorite_per_item(client, catalog, student_user, second_student):
    _favorite(student_user, catalog['demo'])
    _favorite(student_user, catalog['optics'])
    _favorite(second_student, catalog['calculus'])
    flags = _favorite_flags(_login_user(client, student_user).get('/api/materials'))
    assert flags == {
        catalog['demo'].id: True,
        catalog['calculus'].id: False,
        catalog['algebra'].id: False,
        catalog['optics'].id: True,
    }
    other = _favorite_flags(_login_user(client, second_student).get('/api/materials'))
    assert [key for key, value in other.items() if value] == [catalog['calculus'].id]


def test_materials_api_is_favorite_false_for_anonymous_and_staff(client, login_as, catalog, student_user):
    _favorite(student_user, catalog['demo'])
    anonymous = client.get('/api/materials')
    assert set(_favorite_flags(anonymous).values()) == {False}
    for role in ('teacher', 'admin'):
        assert set(_favorite_flags(login_as(role).get('/api/materials')).values()) == {False}


def test_materials_api_is_favorite_respects_filters_and_pages(login_as, catalog, student_user):
    _favorite(student_user, catalog['calculus'])
    client = login_as('student')
    filtered = client.get('/api/materials?search=giai%20tich')
    assert _favorite_flags(filtered) == {catalog['calculus'].id: True}
    assert filtered.json['pagination']['total_records'] == 1
    page_one = _favorite_flags(client.get('/api/materials?limit=2'))
    page_two = _favorite_flags(client.get('/api/materials?limit=2&page=2'))
    assert len(page_one) == len(page_two) == 2
    assert {**page_one, **page_two}[catalog['calculus'].id] is True
    assert list({**page_one, **page_two}.values()).count(True) == 1


# --- Database constraints ---------------------------------------------------

def test_database_rejects_duplicate_favorite(catalog, student_user):
    _favorite(student_user, catalog['demo'])
    db.session.add(FavoriteMaterial(user_id=student_user.id, material_id=catalog['demo'].id))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
    assert _favorite_count() == 1


def test_database_restricts_deleting_favorited_material_or_user(catalog, student_user):
    _favorite(student_user, catalog['demo'])
    for row in (catalog['demo'], student_user):
        db.session.delete(row)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
    assert _favorite_count() == 1

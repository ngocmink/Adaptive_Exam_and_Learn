"""Server-only Supabase Storage API integration; never log keys or signed URLs."""
import json
import re
import unicodedata
from functools import wraps
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

from flask import current_app, make_response, url_for

from config import ROOT


class StorageError(Exception):
    def __init__(self, message='PDF storage is temporarily unavailable.', status=502):
        super().__init__(message)
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Never forward a backend API key to another destination.


def private_response(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        response = make_response(view(*args, **kwargs))
        response.headers['Cache-Control'] = 'private, no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.vary.add('Cookie')
        return response
    return wrapped


def validate_storage_location(bucket, path):
    configured = current_app.config.get('SUPABASE_STORAGE_BUCKET', 'materials')
    if not isinstance(bucket, str) or bucket != configured or not re.fullmatch(r'[A-Za-z0-9_-]+', bucket):
        raise ValueError('Use the configured materials bucket.')
    if (not isinstance(path, str) or not path or len(path) > 1024
            or path.startswith('/') or '\\' in path
            or any(part in ('', '.', '..') for part in path.split('/'))
            or any(ord(char) < 32 or ord(char) == 127 for char in path)
            or not path.lower().endswith('.pdf')):
        raise ValueError('storage_path must be a relative PDF path inside the bucket.')
    return bucket, path


def _settings():
    base = (current_app.config.get('SUPABASE_URL') or '').rstrip('/')
    key = current_app.config.get('SUPABASE_SECRET_KEY') or ''
    parsed = urlsplit(base)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.path
            or parsed.query or parsed.fragment or parsed.username or parsed.password
            or not key.startswith('sb_secret_')):
        raise StorageError('PDF storage is not configured.', 503)
    return base, key


def is_storage_configured():
    """Return True when Supabase Storage URL and secret key are validly configured."""
    try:
        _settings()
    except StorageError:
        return False
    return True


def safe_pdf_filename(title=None, fallback_path=None):
    """Build an ASCII-safe .pdf filename for Content-Disposition and download links."""
    candidates = []
    if title:
        candidates.append(str(title))
    if fallback_path:
        raw_fallback = str(fallback_path).strip()
        if raw_fallback.lower().startswith(('http://', 'https://')):
            raw_path = urlsplit(raw_fallback).path
        else:
            raw_path = raw_fallback.split('?', 1)[0]
        name = PurePosixPath(raw_path).name
        if name:
            candidates.append(name)

    for candidate in candidates:
        base = candidate.strip()
        if base.lower().endswith('.pdf'):
            base = base[:-4]
        folded = unicodedata.normalize('NFKD', base)
        folded = ''.join(ch for ch in folded if unicodedata.category(ch) != 'Mn')
        folded = folded.replace('đ', 'd').replace('Đ', 'D')
        slug = re.sub(r'[^A-Za-z0-9]+', '-', folded).strip('-').lower()
        if slug:
            return f'{slug[:80]}.pdf'
    return 'tai-lieu.pdf'


def append_download_param(signed_url, filename):
    """Attach a download filename query parameter to a signed storage URL."""
    parts = urlsplit(signed_url)
    query_items = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != 'download']
    query_items.append(('download', safe_pdf_filename(filename)))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query_items), parts.fragment))


def local_pdf_relpath(value):
    """Return the relative path inside ROOT/pdf for a local legacy file_url, or None for HTTP(S) URLs."""
    parsed = urlsplit(value or '')
    if parsed.scheme in ('http', 'https') and parsed.netloc and not parsed.username and not parsed.password:
        return None
    path = parsed.path
    if path.startswith('/static/'):
        path = path[len('/static/'):]
    if (parsed.scheme or parsed.netloc or parsed.query or parsed.fragment
            or not path.startswith('pdf/') or '\\' in path
            or any(part in ('', '.', '..') for part in path.split('/'))):
        raise StorageError('This material does not have a supported PDF location.', 404)
    return path[len('pdf/'):]


def local_pdf_exists(relpath):
    """Verify a validated relative path exists as a file inside ROOT/pdf."""
    if not relpath:
        return False
    pdf_root = (ROOT / 'pdf').resolve()
    try:
        candidate = (pdf_root / relpath).resolve()
        candidate.relative_to(pdf_root)
    except (OSError, ValueError):
        return False
    return candidate.is_file()


def inspect_material_source(material):
    """Non-network pre-check of a material's PDF source for reader UI metadata and error states."""
    download_name = safe_pdf_filename(
        getattr(material, 'title', None),
        getattr(material, 'storage_path', None) or getattr(material, 'file_url', None),
    )

    if getattr(material, 'storage_path', None):
        try:
            validate_storage_location(material.storage_bucket, material.storage_path)
        except ValueError:
            return {
                'source_kind': 'storage',
                'source_label': 'Kho lưu trữ bảo mật',
                'download_filename': download_name,
                'initial_error': {
                    'status': 404,
                    'title': 'Vị trí tệp PDF không hợp lệ',
                    'message': 'Đường dẫn lưu trữ của tài liệu này không đúng định dạng cho phép.',
                    'hint': 'Vui lòng báo cho giảng viên hoặc quản trị viên kiểm tra lại nguồn tệp PDF của tài liệu.',
                },
            }
        if not is_storage_configured():
            return {
                'source_kind': 'storage',
                'source_label': 'Kho lưu trữ bảo mật',
                'download_filename': download_name,
                'initial_error': {
                    'status': 503,
                    'title': 'Dịch vụ lưu trữ PDF tạm thời chưa sẵn sàng',
                    'message': 'Hệ thống lưu trữ tệp PDF bảo mật hiện chưa được cấu hình hoặc đang tạm gián đoạn.',
                    'hint': 'Bạn vẫn có thể xem thông tin bài học và chuyển sang luyện tập ngay, hoặc thử tải lại sau ít phút.',
                },
            }
        return {
            'source_kind': 'storage',
            'source_label': 'Kho lưu trữ bảo mật',
            'download_filename': download_name,
            'initial_error': None,
        }

    if getattr(material, 'file_url', None):
        try:
            relpath = local_pdf_relpath(material.file_url)
        except StorageError:
            return {
                'source_kind': 'invalid',
                'source_label': 'Nguồn tệp không hỗ trợ',
                'download_filename': download_name,
                'initial_error': {
                    'status': 404,
                    'title': 'Không tìm thấy nguồn PDF hợp lệ',
                    'message': 'Tài liệu hiện không có đường dẫn tệp PDF hợp lệ để hiển thị.',
                    'hint': 'Vui lòng quay lại kho học tập hoặc báo cho giảng viên cập nhật tệp tài liệu.',
                },
            }
        if relpath is not None:
            if not local_pdf_exists(relpath):
                return {
                    'source_kind': 'local',
                    'source_label': 'Tài liệu PDF nội bộ',
                    'download_filename': download_name,
                    'initial_error': {
                        'status': 404,
                        'title': 'Không tìm thấy tệp PDF trên máy chủ',
                        'message': 'Tệp PDF tương ứng với tài liệu này hiện không tồn tại hoặc đã bị di chuyển.',
                        'hint': 'Bạn vẫn có thể luyện tập các câu hỏi thuộc bài học này hoặc quay lại kho học tập.',
                    },
                }
            return {
                'source_kind': 'local',
                'source_label': 'Tài liệu PDF nội bộ',
                'download_filename': download_name,
                'initial_error': None,
            }
        return {
            'source_kind': 'external',
            'source_label': 'Liên kết PDF trực tuyến',
            'download_filename': download_name,
            'initial_error': None,
        }

    return {
        'source_kind': 'missing',
        'source_label': 'Chưa gắn tệp PDF',
        'download_filename': download_name,
        'initial_error': {
            'status': 404,
            'title': 'Tài liệu chưa có tệp PDF đính kèm',
            'message': 'Giảng viên chưa đính kèm đường dẫn tệp PDF cho tài liệu này.',
            'hint': 'Hãy thử chuyển sang luyện tập thích ứng hoặc chọn tài liệu khác trong cùng môn học.',
        },
    }


def storage_json(method, path, body=None):
    base, key = _settings()
    request = Request(base + '/storage/v1/' + path,
        data=json.dumps(body).encode('utf-8') if body is not None else None,
        headers={'apikey': key, 'Content-Type': 'application/json', 'Accept': 'application/json'},
        method=method)
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            return json.loads(response.read(65536))
    except HTTPError as error:
        # Read only enough to distinguish a missing object. Do not expose upstream bodies.
        try:
            details = json.loads(error.read(65536))
            missing = details.get('error') in ('not_found', 'Not Found') or details.get('statusCode') in (404, '404')
        except (ValueError, AttributeError):
            missing = False
        error.close()
        if error.code == 404 or missing:
            raise StorageError('PDF file was not found in storage.', 404) from None
        raise StorageError() from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise StorageError() from None


def create_pdf_url(bucket, path):
    validate_storage_location(bucket, path)
    base, _ = _settings()
    object_path = quote(bucket, safe='') + '/' + quote(path, safe='/')
    result = storage_json('POST', 'object/sign/' + object_path, {'expiresIn': 3600})
    if not isinstance(result, dict):
        raise StorageError()
    signed = result.get('signedURL', '')
    if not isinstance(signed, str):
        raise StorageError()
    # The REST API returns /object/sign/...; support a full same-origin URL too.
    if signed.startswith('/object/sign/'):
        signed = base + '/storage/v1' + signed
    elif signed.startswith('/storage/v1/object/sign/'):
        signed = base + signed
    expected = urlsplit(base)
    parsed = urlsplit(signed)
    if ((parsed.scheme, parsed.netloc) != (expected.scheme, expected.netloc)
            or parsed.path != '/storage/v1/object/sign/' + object_path
            or not parsed.query or parsed.fragment
            or any(ord(c) < 32 for c in signed)):
        raise StorageError()
    return signed


def legacy_pdf_url(value):
    """Normalize old pdf/... paths without exposing the whole project root."""
    parsed = urlsplit(value or '')
    if parsed.scheme in ('http', 'https') and parsed.netloc and not parsed.username and not parsed.password:
        return value
    path = parsed.path
    if path.startswith('/static/'):
        path = path[len('/static/'):]
    if (parsed.scheme or parsed.netloc or parsed.query or parsed.fragment
            or not path.startswith('pdf/') or '\\' in path
            or any(part in ('', '.', '..') for part in path.split('/'))):
        raise StorageError('This material does not have a supported PDF location.', 404)
    return url_for('static', filename=path)


def material_source(body, existing=None):
    """Validate an admin's complete source replacement, leaving other updates alone."""
    if existing is not None and not any(k in body for k in ('file_url','storage_bucket','storage_path')):
        return {}
    path = body.get('storage_path') or None
    bucket = body.get('storage_bucket') or None
    file_url = body.get('file_url') or None
    if path or bucket:
        bucket = bucket or current_app.config.get('SUPABASE_STORAGE_BUCKET', 'materials')
        validate_storage_location(bucket, path)
        if file_url:
            raise ValueError('Choose a storage path or a file URL, not both.')
        return {'storage_bucket': bucket, 'storage_path': path, 'file_url': None}
    if not isinstance(file_url, str) or not file_url.strip():
        raise ValueError('Provide a file_url or storage_path.')
    try:
        legacy_pdf_url(file_url.strip())
    except StorageError as error:
        raise ValueError(str(error)) from None
    return {'file_url': file_url.strip(), 'storage_bucket': None, 'storage_path': None}

"""
MODELS (Mô hình dữ liệu)
==========================
File này định nghĩa CÁC BẢNG trong database.

Ví dụ: Bảng "User" lưu thông tin người dùng.

Mỗi class = 1 bảng trong database.
Mỗi biến trong class = 1 cột trong bảng.

Khi frontend gửi email + password, backend sẽ dùng Model này
để TÌM user trong database và SO SÁNH password.
"""

from app.extensions import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    """
    Bảng User trong database.
    
    Tương đương file users.xlsx trong legacy code,
    nhưng dùng database thay vì Excel.
    
    Cấu trúc bảng:
    +----+--------+------------------+------------+-----------+------------------+
    | id | name   | email            | phone      | studytype | password_hash    |
    +----+--------+------------------+------------+-----------+------------------+
    | 1  | Minh   | minh@email.com   | 0901234567 | Formula   | pbkdf2:sha256... |
    +----+--------+------------------+------------+-----------+------------------+
    """
    
    # Tên bảng trong database (nếu không đặt, Flask tự đặt = 'user')
    __tablename__ = 'users'

    # Các cột (columns):
    id = db.Column(db.Integer, primary_key=True)          # Khóa chính, tự tăng
    name = db.Column(db.String(100), nullable=False)       # Tên người dùng
    email = db.Column(db.String(120), unique=True, nullable=False)  # Email (không trùng)
    phone = db.Column(db.String(20))                       # Số điện thoại
    studytype = db.Column(db.String(20))                   # Phương pháp học (Formula/Visual)
    password_hash = db.Column(db.String(256), nullable=False)  # Mật khẩu đã mã hóa

    def set_password(self, password):
        """
        Mã hóa mật khẩu trước khi lưu vào database.
        
        Tại sao không lưu mật khẩu gốc?
        - Nếu database bị hack, hacker không đọc được mật khẩu.
        - 'abc123' → 'pbkdf2:sha256:260000$...' (không thể giải ngược)
        """
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """
        So sánh mật khẩu người dùng nhập với mật khẩu đã mã hóa.
        
        Ví dụ:
        - User nhập: 'abc123'
        - Database lưu: 'pbkdf2:sha256:260000$...'
        - Hàm này mã hóa 'abc123' rồi so sánh → True/False
        """
        return check_password_hash(self.password_hash, password)

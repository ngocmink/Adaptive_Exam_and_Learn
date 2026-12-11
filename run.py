"""
RUN.PY - Điểm khởi chạy ứng dụng
===================================
Chạy file này để start server: python run.py

Sau khi chạy, mở trình duyệt → http://localhost:5000
"""

from app import create_app

app = create_app()

if __name__ == '__main__':
    # debug=True: Tự reload khi sửa code, hiện lỗi chi tiết trên trình duyệt
    # Chỉ dùng khi phát triển, KHÔNG dùng khi deploy thật
    app.run(debug=True)

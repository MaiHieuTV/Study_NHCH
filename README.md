# StudyHub NHCH

Hệ thống ôn tập câu hỏi trắc nghiệm đa môn, chạy 100% trên GitHub Pages.

## Cấu trúc

```
├── index.html                     ← App chính (tải data từ assets/)
├── assets/
│   ├── generated-data.json        ← Tự động build bởi Actions
│   └── unverified-report.json     ← Danh sách câu chưa có ĐA
├── answers/
│   ├── manual-answers.json        ← Đáp án thủ công (xuất từ Quản trị)
│   └── online-answers.json        ← Đáp án tìm tự động (Actions)
├── subjects/
│   └── <slug>/
│       ├── subject.json           ← Tên, mã môn (tùy chọn)
│       └── sources/               ← File PDF/DOCX/JSON nguồn
└── tools/                         ← Script Python build
```

## Thêm môn học mới

1. Tạo thư mục `subjects/<ten-mon>/sources/`
2. Thả file PDF/DOCX vào — hỗ trợ:
   - **Có đáp án inline (bold/màu)** trong Word → tự nhận diện
   - **Có bảng đáp án** cuối file → tự nhận diện
   - **Có section đáp án** dạng "1. C  2. A …" → tự nhận diện
   - **Không có đáp án** → vào Quản trị để nhập thủ công
3. Tùy chọn tạo `subjects/<ten-mon>/subject.json`:
   ```json
   { "name": "Tên đầy đủ môn học", "code": "MÃ", "icon": "X" }
   ```
4. Push lên GitHub → Actions chạy ~2 phút → xong

## Nhập đáp án thủ công

1. Vào **Quản trị** → nhập tài khoản, mật khẩu và GitHub Token đã cấu hình cho hệ thống
2. Tab **Nhập đáp án** → chọn đáp án từng câu
3. Nút **Xuất manual-answers.json** → thay thế file trong repo → push

## Deploy GitHub Pages

Settings → Pages → Source: **Deploy from branch** → `main` / `/ (root)`

URL: `https://<username>.github.io/<repo-name>/`

## Tính năng

- 🎯 2 chế độ: Luyện tập (thấy kết quả ngay) & Thi thử (có đếm giờ)
- 🔀 Trộn câu hỏi và đáp án
- ✅ Xác nhận trước khi chốt đáp án (tùy chọn)
- 🚩 Đánh dấu câu phân vân
- 💾 Autosave bài làm dở, khôi phục khi F5
- ✕ Bỏ bài giữa chừng (không lưu tiến trình)
- 📊 Xem lại câu đúng/sai sau khi nộp
- 🔍 Lọc ngân hàng câu theo nhiều tiêu chí
- ⌨️ Phím tắt: 1–4 chọn đáp án, ←→ chuyển câu, F đánh dấu
- 🌐 Tự tìm đáp án qua AI (trong tab Quản trị)
- ⚠️ Đánh dấu câu "chưa chắc" cho admin
- 📝 Nhật ký thao tác quản trị

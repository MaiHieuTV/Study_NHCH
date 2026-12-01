# StudyHub Multi-Agent v6

## Luồng
Web Admin -> GitHub Contents API -> `workflow_dispatch` -> Worker -> Manager -> Supervisor -> Reporter -> rebuild -> commit -> Web polling -> reload.

## 4 Agent
- Worker: parse XLSX/XLS/CSV/DOCX/PDF/TXT/MD/JSON, classify level/type, extract DOCX/PDF images.
- Manager: subject merge/overwrite, missing-answers, questions data.
- Supervisor: syntax/options/duplicates/confidence and UNSURE.
- Reporter: UTC+7 report and max 10 JSON logs.

## Security
- GitHub token chỉ nằm trong session của trình duyệt.
- API/LLM secrets không đặt trong client; dùng GitHub Secrets trong workflow/worker.
- SHA của `assets/generated-data.json` được kiểm tra trước thao tác upload.

## Overwrite
Khi trùng môn, Web yêu cầu 2 lần xác nhận. Workflow nhận `source_file`, sao lưu đúng file upload mới, xóa thư mục môn cũ rồi phục hồi file mới trước khi chạy Agent.

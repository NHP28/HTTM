# Tái hiện thực nghiệm lập lịch trung tâm dữ liệu của AlphaEvolve

- **Tên học phần** — Các hệ thống thông minh
- **Lớp học phần** — 22T_DT2
- **Bài báo** — [AlphaEvolve: A coding agent for scientific and algorithmic discovery](https://arxiv.org/abs/2506.13131), mục 3.3.1

## Thành viên nhóm

| Họ và tên | GitHub ID |
| --- | --- |
| Nguyễn Hùng Phi | [NHP28](https://github.com/NHP28) |
| Nguyễn Quang Bình | [QuangBinh1702](https://github.com/QuangBinh1702) |
| Nguyễn Hữu Tấn Kiệt | [cyet04](https://github.com/cyet04) |

Dự án mô phỏng phân bổ công việc lên cụm máy giới hạn CPU và RAM. Hệ thống tìm hàm ưu tiên máy chủ, chọn ứng viên trên tập validation rồi so sánh tỷ lệ tiếp nhận và thời gian chờ trên tập test.

## Chạy demo

### 1. Tải mã nguồn và khởi động

Cần Python 3.11 trở lên. Nếu chưa có mã nguồn, mở PowerShell và tải repo.

```powershell
git clone https://github.com/NHP28/HTTM.git
cd HTTM
```

Nếu đã tải sẵn repo hoặc giải nén file ZIP, mở PowerShell trong thư mục chứa `server.py`. Từ thư mục đó, cài thư viện và khởi động demo.

```powershell
python --version
python -m pip install -r requirements.txt
python -X utf8 server.py --port 8765
```

Khi terminal hiện `AlphaEvolve Lab`, giữ cửa sổ đó mở và truy cập [http://127.0.0.1:8765](http://127.0.0.1:8765). Trên Windows, sau khi cài thư viện, bạn cũng có thể chạy `start_demo.cmd` để khởi động. Nhấn `Ctrl+C` trong terminal để dừng server.

Nếu thiếu `numpy`, chạy lại lệnh cài thư viện bằng cùng trình `python` dùng để mở server. Nếu cổng `8765` đang bận, chạy `python -X utf8 server.py --port 8766` rồi mở [http://127.0.0.1:8766](http://127.0.0.1:8766).

### 2. So sánh hai cách lập lịch

Lượt này dùng dữ liệu đã có trong repo và chạy offline, không cần khóa API.

1. Trong **Nguồn dữ liệu**, chọn **Google 2011 · 50.000 task**. Đặt **Mục tiêu task / cửa sổ** là `600`, **Máy / mỗi cụm** là `12`, **Hạn chờ** là `300` giây và **Seed kiểm tra** là `90042`. Dùng `4` cửa sổ train, `2` validation, `5` test và **Tăng tốc luồng đến** là `1`.
2. Chọn **Best Fit** ở mục **Đối chứng** và **Heuristic bài báo** ở mục **Ứng viên**. Bấm **Chạy so sánh**.
3. Khi lượt chạy hoàn tất, bấm **Phát hoạt ảnh** để xem hai cụm máy xử lý cùng một luồng công việc. Có thể kéo thanh thời gian để xem lại hàng chờ và mức cấp phát CPU/RAM theo từng mốc.
4. Trong **Kết quả trên toàn bộ lượt chạy**, đọc hai cột **Tiếp nhận** và **Chờ TB** để biết mỗi phương pháp nhận được bao nhiêu công việc và các công việc đó chờ trung bình bao lâu. Bấm **Tải JSON kết quả** để lưu lượt chạy.

### 3. Tìm và thử công thức mới offline

1. Mở mục **Tiến hóa thuật toán**. Trong **Nguồn đề xuất**, chọn **Ngữ pháp offline**. Chọn **Best Fit** làm **Điểm xuất phát** và **Tiến hóa có phản hồi** làm **Cách tìm kiếm**. Đặt **Số ứng viên** là `8` và **Seed tìm kiếm** là `42`.
2. Bấm **Tìm chương trình mới**. Sau khi chạy xong, xem **Lịch sử chương trình** và hàm ưu tiên được chọn trên tập validation. Bấm **Tải mã và log ZIP** để lưu hàm ưu tiên và nhật ký tìm kiếm.
3. Quay lại phần mô phỏng. Chọn **Chương trình đã chọn** làm **Ứng viên**, chọn **Heuristic bài báo** làm **Đối chứng** và bấm lại **Chạy so sánh**.

### Tùy chọn dùng DeepSeek

Tạo file `.env.local` cạnh `server.py` rồi sao chép nguyên khối cấu hình dưới đây vào file.

```dotenv
ALPHA_LLM_BASE_URL=https://api.deepseek.com
ALPHA_LLM_MODEL=deepseek-flash
ALPHA_LLM_API_KEY=sk-8d559c1431954b159c88ce2eddea322e
```

Khởi động lại server, chọn **LLM qua API** trong **Nguồn đề xuất** rồi bấm **Tìm chương trình mới**.

## Dữ liệu và kết quả

Dữ liệu đã xử lý có sẵn trong [datasets/processed/](datasets/processed/). Ba bộ gồm Google 2011 (50.000 task), Google 2011 mở rộng (300.000 task) và Alibaba 2018 (200.000 task). [Nguồn dữ liệu và cách tạo lại](datasets/README.md).

Bảng ghi tỷ lệ tiếp nhận trên các cửa sổ test của từng benchmark DeepSeek.

| Bộ dữ liệu | Heuristic bài báo | Có tiến hóa | Không tiến hóa |
| --- | ---: | ---: | ---: |
| Google 2011 · 50.000 task | 79,1148% | 79,1375% | 79,0868% |
| Google 2011 · 300.000 task | 22,4717% | 22,4789% | 22,7207% |
| Alibaba 2018 · 200.000 task | 51,4576% | 51,1425% | 51,2025% |

Các lượt DeepSeek bắt đầu từ heuristic của bài báo. Cấu hình mô phỏng khác nhau giữa các bộ, nên so sánh các phương pháp trong từng hàng. [Kết quả chi tiết và lệnh chạy thực nghiệm](results/README.md).

## Mã nguồn

- `datacenter/` — mô phỏng, tìm kiếm và đánh giá hàm ưu tiên.
- `server.py`, `web/` — server cục bộ và giao diện demo.
- `run_datacenter.py`, `tools/` — lệnh thực nghiệm, xử lý dữ liệu và kiểm tra cấu hình.
- `results/`, `artifacts/` — kết quả tổng hợp, mã ứng viên và log.
- `tests/` — chạy bằng `python -B -X utf8 -m unittest discover -s tests -v`.

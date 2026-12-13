# Kết quả hiện hành

Đã bổ sung `google2011_extended` (300.000 task) và `alibaba2018` (200.000 task), kiểm tra tính toàn vẹn ở `data_validation/` và hoàn tất benchmark DeepSeek (`deepseek-flash`, 16 vòng × 6 lượt, 12/6/8 cửa sổ) cho cả hai profile mới. `alibaba2018_load_check.json` ghi lại bước kiểm tra tải chỉ trên bốn cửa sổ train đầu trước khi cố định cấu hình benchmark. Các kết quả DeepSeek 50.000 task cũ được giữ nguyên riêng biệt bên dưới.

Benchmark mới sẽ lưu tên `benchmark_<provider>_<dataset>.json` và tên model có hậu tố dataset. `datacenter/benchmark.json` tiếp tục trỏ đến benchmark hoàn tất gần nhất; các study và kết quả theo dataset giữ riêng.

## Đối chiếu ba study DeepSeek

Cả ba study khởi tạo bằng heuristic Hình 6, giữ cùng tập test trong hai chế độ và chọn ứng viên bằng validation. Tổng cộng có 18 lượt hoàn tất, 240 phản hồi API, 234 đề xuất hợp lệ và 460.012 token. Sáu đề xuất bị loại vì biểu thức vượt giới hạn AST, đều trong lượt `evolution` seed 7 của Google mở rộng. Có 738/738 bản ghi audit hợp lệ ở test chính và test bổ sung. Một lượt Alibaba ngoài 18 lượt hoàn tất dừng sau một phản hồi được lưu, nên thống kê trên mô tả ngân sách của các lượt hoàn tất.

| Tập dữ liệu | Heuristic bài báo: nhận / chờ | Có tiến hóa: Δ nhận / Δ chờ | Không tiến hóa: Δ nhận / Δ chờ | Có tiến hóa: seed thắng / hòa / thua theo tiếp nhận |
| --- | ---: | ---: | ---: | ---: |
| [Google 50k](datacenter/studies/fc6e98514566abca/benchmark.json) | 79,1148% / 35,7875 s | +0,0226 đpt / +0,1215 s | −0,0281 đpt / +0,1050 s | 1 / 2 / 0 |
| [Google 300k](datacenter/studies/eedd967f509a7627/benchmark.json) | 22,4717% / 79,8190 s | +0,0072 đpt / −0,5145 s | +0,2490 đpt / +2,3455 s | 1 / 1 / 1 |
| [Alibaba 200k](datacenter/studies/e3982091da6c96b6/benchmark.json) | 51,4576% / 9,8610 s | −0,3151 đpt / −0,0613 s | −0,2551 đpt / −0,0412 s | 0 / 0 / 3 |

Các ô Δ so với heuristic bài báo chạy trên cùng cửa sổ. Bảng dùng trung bình đều theo cửa sổ, sau đó theo seed. Cách tính gộp task `tổng accepted / tổng jobs` cho Google 300k là 14,4864% với công thức bài báo, 14,4890% với tiến hóa và 14,6731% với không tiến hóa. Khác biệt giữa hai cách tính cho thấy các cửa sổ có số task và độ khó khác nhau. Chờ trung bình chỉ tính trên task được nhận và nên đọc cùng tỷ lệ tiếp nhận.

Trên Google 300k, chế độ có tiến hóa nhỉnh hơn heuristic bài báo về hai chỉ số trung bình, nhưng tỷ lệ tiếp nhận vẫn thấp hơn Best Fit (22,6042%). Chế độ không tiến hóa đạt tiếp nhận cao nhất trong bảng và chờ lâu hơn heuristic bài báo. Ba seed cùng dùng một bộ cửa sổ, nên chỉ mô tả biến động tìm kiếm. Các cấu hình giữa ba study khác nhau, vì vậy so sánh thuật toán trong từng study sẽ phù hợp hơn so sánh tỷ lệ tuyệt đối giữa các bộ dữ liệu.

Hai chế độ có cùng số lượt gọi API trong mỗi study. Chi phí token khác nhau do chế độ tiến hóa truyền thêm phản hồi và các chương trình trước. Ví dụ trên Google 300k, `evolution` dùng 132.781 token và `no_evolution` dùng 60.544 token.

Mục 3.3.1 đánh giá công thức xếp hạng máy trong bộ mô phỏng nội bộ, sau đó đo mức thu hồi trung bình 0,7% tài nguyên hạ tầng sau triển khai Borg. Dự án áp dụng công thức đó làm đối chứng cho tỷ lệ tiếp nhận và chờ trong mô phỏng CPU/RAM. [Bài báo AlphaEvolve, mục 3.3.1 và Hình 6](https://arxiv.org/html/2506.13131v1#S3.SS3.SSS1).

Các kết quả mới nằm trong `datacenter/`. Mỗi file ghi rõ nguồn dữ liệu trong `configuration.dataset`, cấu hình, hash và nguồn đề xuất offline/API.

`datacenter/benchmark_offline.json` và `benchmark_api.json` lưu riêng từng nguồn. File `benchmark.json` là bộ hoàn chỉnh vừa chạy. Các file trong `datacenter/studies/<study_id>/` gồm plan đóng băng trước chạy, checkpoint từng lượt đã hoàn tất và bảng tổng hợp. Cặp so sánh phải cùng hash workload. Các seed thay đổi tìm kiếm, không lấy lại mẫu dataset Google.

Các kết quả cũ dùng `bestfit_start_v2`; bộ DeepSeek mới dùng `priority_search_v3`. Phải đọc `initial_policy` và `paper_role`: xuất phát từ Best Fit khác với cải tiến từ heuristic bài báo. Phân biệt kết quả offline, API thật và transport kiểm thử. Không diễn giải tỷ lệ tiếp nhận task là mức thu hồi tài nguyên 0,7% trong bài báo.

Kết quả tổng hợp trước khi dọn nằm trong `../archive/20261203_cleanup/`. Không trộn chúng với các kết quả `google2011` mới.

## Lệnh chạy thực nghiệm

Chạy từ thư mục gốc của repo. Hai lệnh sau tìm kiếm ứng viên offline rồi đánh giá với Best Fit trên một cửa sổ test bổ sung.

```powershell
python -B -X utf8 run_datacenter.py train --dataset google2011 --provider offline --jobs 600 --machines 12 --max-wait 300 --rounds 8 --seed 42
python -B -X utf8 run_datacenter.py compare --dataset google2011 --jobs 600 --machines 12 --max-wait 300 --seed 90042 --baseline best_fit
```

Để chạy lại cấu hình của ba benchmark DeepSeek, thiết lập `.env.local` bằng cấu hình DeepSeek trong `.env.example` và khóa API của bạn. Mỗi benchmark chạy ba seed (`7`, `19`, `42`) ở hai chế độ, cùng xuất phát từ heuristic bài báo. Kết quả có thể thay đổi theo phản hồi API.

```powershell
python -B -X utf8 tools/check_llm_config.py
python -B -X utf8 run_datacenter.py benchmark --dataset google2011 --provider api --initial-policy paper --jobs 1200 --machines 12 --max-wait 300 --rounds 8
python -B -X utf8 run_datacenter.py benchmark --dataset google2011_extended --provider api --initial-policy paper --jobs 1200 --machines 12 --max-wait 300 --rounds 16
python -B -X utf8 run_datacenter.py benchmark --dataset alibaba2018 --provider api --initial-policy paper --jobs 2000 --machines 4 --max-wait 30 --arrival-speedup 1000 --rounds 16
```

Hai ví dụ sau chạy một lượt tìm kiếm mở rộng với 32 đề xuất. Google tăng số cửa sổ lên 24 train, 8 validation và 12 test. Với Alibaba, `--arrival-speedup 1000` nén khoảng cách giữa các mốc đến và giữ nguyên yêu cầu CPU/RAM, thời lượng công việc.

```powershell
python -B -X utf8 run_datacenter.py train --dataset google2011_extended --provider api --initial-policy paper --jobs 1200 --machines 12 --max-wait 300 --rounds 32 --train-windows 24 --validation-windows 8 --test-windows 12
python -B -X utf8 run_datacenter.py train --dataset alibaba2018 --provider api --initial-policy paper --jobs 2000 --machines 4 --max-wait 30 --arrival-speedup 1000 --rounds 32
```

Xem các tham số bằng `python -B -X utf8 run_datacenter.py --help`.

## DeepSeek trên Google 2011 mở rộng (`google2011_extended`) — đã hoàn tất

Study **`eedd967f509a7627`**, protocol **`priority_search_v3`**, model **`deepseek-flash`**, `--initial-policy paper`. Cấu hình: mục tiêu 1.200 task/lô, 12 máy, hạn chờ 300 giây, 16 đề xuất/lượt, seed 7/19/42 và hai chế độ; 12 cửa sổ train (13.431 task), 6 validation (5.430 task), 8 test (12.674 task). Tổng 96 đề xuất (90/96 hợp lệ), 96 lần gọi HTTP, 193.325 token, ~659 giây, 276/276 mục audit hợp lệ.

| Phương pháp | Tiếp nhận TB | Chờ TB | Chênh lệch so với bài báo |
| --- | ---: | ---: | ---: |
| First Fit / Best Fit | 22,6042% | 81,9765 giây | +0,1325 đpt |
| Cân bằng phần dư | 22,5930% | 81,5532 giây | +0,1213 đpt |
| Heuristic bài báo | 22,4717% | 79,8190 giây | 0 |
| DeepSeek có tiến hóa | 22,4789% | 79,3045 giây | +0,0072 đpt (chờ -0,5145s) |
| DeepSeek không tiến hóa | 22,7207% | 82,1645 giây | +0,2490 đpt (chờ +2,3455s) |

SD giữa 3 seed tìm kiếm: `evolution` = 0,0490 đpt, `no_evolution` = 0,3021 đpt. Tệp số liệu: `datacenter/benchmark_api_deepseek-flash_paper_google2011_extended.json`, `datacenter/deepseek_vs_paper_google2011_extended.json` và `datacenter/studies/eedd967f509a7627/`.

## DeepSeek trên Alibaba 2018 (`alibaba2018`) — đã hoàn tất

Study **`e3982091da6c96b6`**, protocol **`priority_search_v3`**, model **`deepseek-flash`**, `--initial-policy paper`. Cấu hình: mục tiêu 2.000 task/lô, 4 máy, hạn chờ 30 giây, `--arrival-speedup 1000`, 16 đề xuất/lượt, seed 7/19/42 và hai chế độ; 12 cửa sổ train (23.850 task), 6 validation (11.995 task), 8 test (15.860 task). Tổng 96/96 đề xuất hợp lệ, 96 lần gọi HTTP, 189.878 token, ~652 giây, 276/276 mục audit hợp lệ.

| Phương pháp | Tiếp nhận TB | Chờ TB | Chênh lệch so với bài báo |
| --- | ---: | ---: | ---: |
| First Fit / Best Fit | 48,4463% | 10,0541 giây | -3,0113 đpt |
| Cân bằng phần dư | 50,7257% | 9,8554 giây | -0,7319 đpt |
| Heuristic bài báo | 51,4576% | 9,8610 giây | 0 |
| DeepSeek có tiến hóa | 51,1425% | 9,7996 giây | -0,3151 đpt (chờ -0,0613s) |
| DeepSeek không tiến hóa | 51,2025% | 9,8198 giây | -0,2551 đpt (chờ -0,0412s) |

SD giữa 3 seed tìm kiếm là 0,1164 đpt với `evolution` và 0,0208 đpt với `no_evolution`. Hai chế độ hơn Best Fit/First Fit lần lượt 2,6962 và 2,7562 đpt, hơn cân bằng phần dư 0,4168 và 0,4768 đpt. Cả hai thấp hơn heuristic bài báo ở từng seed trên test chính. Chênh lệch mức tiếp nhận giữa các giai đoạn thời gian gợi ý sự thay đổi về tải. Cần thêm phân tích để xác định nguyên nhân khiến thứ hạng thay đổi. Alibaba dùng `start_time` làm mốc đến thay thế và nén khoảng cách đến 1.000 lần theo cấu hình đã cố định. Tệp số liệu nằm tại `datacenter/benchmark_api_deepseek-flash_paper_alibaba2018.json`, `datacenter/deepseek_vs_paper_alibaba2018.json` và `datacenter/studies/e3982091da6c96b6/`.

Trong đúng các cửa sổ Alibaba của study này, thời lượng task trung vị ở train, validation và test lần lượt là 58, 25 và 15 giây. Đây là một khác biệt quan sát được giữa các tập. Con số 36,8774% tiếp nhận ở train và 51,4576% ở test của heuristic bài báo phản ánh cả cấu hình cụm lẫn workload từng giai đoạn.

### Thực nghiệm bổ sung trên các cửa sổ Alibaba còn lại

`tools/refine_alibaba.py` chấm 126 biểu thức khác AST, gồm các đề xuất DeepSeek đã lưu, một lưới biến thể trọng số và các baseline dạng biểu thức. Cấu hình vẫn là 4 máy, mục tiêu 2.000 task/cửa sổ, hạn chờ 30 giây và tăng tốc 1.000 lần. Script chấm 12 cửa sổ train trải theo thời gian, chọn 16 biểu thức và thêm công thức bài báo để chấm trên 11 cửa sổ validation. Chọn biểu thức có utility cao nhất trong số ứng viên tăng cả tỷ lệ tiếp nhận và utility so với công thức bài báo trên validation. Đề xuất được chọn là **ứng viên 4 của DeepSeek seed 7, chế độ tiến hóa**, từ lượt `20261212T093248_a7f22fd2e3`. Lượt bổ sung dùng lại phản hồi DeepSeek đã lưu và không phát sinh gọi API.

Sau khi lưu quyết định chọn, script đánh giá 11 cửa sổ test từ chỉ số 10 đến 20, chứa 20.143 task thuộc các job tách khỏi những cửa sổ test và demo Alibaba đã lưu trước đó. Tỷ lệ tiếp nhận và chờ trong bảng là trung bình đều theo cửa sổ. Cột số task nhận là tổng trực tiếp.

| Heuristic | Tiếp nhận TB | Chờ TB | Số task nhận |
| --- | ---: | ---: | ---: |
| First Fit | 48,1532% | 5,9919 s | 8.822 |
| Best Fit | 48,1532% | 5,9903 s | 8.822 |
| Cân bằng phần dư | 49,8339% | 5,5041 s | 9.191 |
| Heuristic bài báo | 50,2074% | 5,4990 s | 9.273 |
| Đề xuất DeepSeek được chọn lại | **50,6911%** | **5,4175 s** | **9.379** |

Chênh lệch so với heuristic bài báo là **+0,4836 điểm phần trăm**, **−0,0814 giây** và **+106 task**. Ứng viên thắng 3 cửa sổ, hòa 6 và thua 2 theo số task nhận. Cửa sổ chỉ số 13 đóng góp 99 trong 106 task tăng ròng. Cả 55 lịch phân bổ đều qua kiểm tra độc lập. Xem kết quả như một lượt chọn lại ứng viên cho Alibaba với tập test khác. Benchmark ba seed trên tám cửa sổ test ban đầu vẫn cho thứ hạng đã nêu phía trên.

Chạy `python -B -X utf8 tools/refine_alibaba.py` để đọc kết quả lưu theo kế hoạch hiện hành. Kế hoạch ghi hash dữ liệu, cửa sổ và mã nguồn. [Kế hoạch](datacenter/alibaba_refinement/plan.json), [quyết định chọn](datacenter/alibaba_refinement/selection.json), [kết quả theo cửa sổ](datacenter/alibaba_refinement/result.json).

### Chọn lại công thức DeepSeek theo độ ổn định trên Alibaba

`tools/refine_alibaba_stable.py` chấm lại 91 công thức DeepSeek đã lưu trên 21 cửa sổ validation, với cùng cấu hình mô phỏng Alibaba. Công thức đủ điều kiện khi mức tăng tiếp nhận trung bình dương, số cửa sổ thắng ít nhất bằng số cửa sổ thua và mức giảm ở từng cửa sổ tối đa 1 điểm phần trăm. Điểm xếp hạng giới hạn phần tăng ở mỗi cửa sổ ở 1 điểm phần trăm để giảm ảnh hưởng của một cửa sổ tăng mạnh. Có 29 công thức đạt điều kiện. Mẫu 15 của lượt `20261212T094206_2f8080fd3b` đứng đầu, tăng trung bình 0,267 điểm phần trăm và thắng 9, hòa 8, thua 4 cửa sổ validation so với heuristic của bài báo.

| Nhóm test đã lưu | Chọn theo utility | Chọn theo độ ổn định | Chênh lệch thời gian chờ của cách chọn mới |
| --- | ---: | ---: | ---: |
| Benchmark gốc, 8 cửa sổ | −0,588 điểm phần trăm, −94 task | −0,278 điểm phần trăm, −45 task | −0,055 giây |
| Thực nghiệm bổ sung, 11 cửa sổ | +0,484 điểm phần trăm, +106 task | +0,045 điểm phần trăm, +10 task | −0,116 giây |

Mỗi ô chênh lệch lấy heuristic của bài báo làm mốc. Tỷ lệ tiếp nhận và thời gian chờ là trung bình đều theo cửa sổ. Quy tắc mới giảm mức hụt tiếp nhận ở benchmark gốc, đồng thời cho mức tăng nhỏ hơn ở nhóm bổ sung. Đây là đối chiếu hồi cứu trên các nhóm test đã lưu. Chạy `python -B -X utf8 tools/refine_alibaba_stable.py` để tái lập kết quả bằng các phản hồi có sẵn. [Kế hoạch](datacenter/alibaba_stable_selection/plan.json), [quyết định chọn](datacenter/alibaba_stable_selection/selection.json), [kết quả kiểm tra lại](datacenter/alibaba_stable_selection/result.json).

### Đối chứng phản hồi về task hết hạn chờ

Mỗi cặp DeepSeek Flash bắt đầu từ công thức Hình 6, dùng cùng các cửa sổ train/validation Alibaba và cùng ngân sách 6 đề xuất mỗi lượt. Ba cặp dùng seed 7, 19 và 42, tổng cộng 36 đề xuất hợp lệ. Lượt phản hồi chuẩn gửi điểm train và lịch sử tạo công thức. Lượt mở rộng gửi thêm các cửa sổ train có mức tiếp nhận thấp so với Hình 6, kèm thống kê thiếu CPU, thiếu RAM hoặc hai tài nguyên còn trống ở các máy khác nhau tại thời điểm hết hạn. Validation dùng để chọn công thức. Google chỉ dùng để đánh giá công thức đã chốt từ Alibaba.

| Tập đánh giá | Phản hồi chuẩn so với Hình 6 | Phản hồi hết hạn so với Hình 6 | Thời gian chờ so với Hình 6, chuẩn / hết hạn |
| --- | ---: | ---: | ---: |
| Alibaba benchmark cũ, 15.860 task | −3,0 task, −0,017 điểm % | −148,7 task, −0,930 điểm % | −0,063 / −0,031 giây |
| Alibaba giữ riêng, 15.892 task | −21,7 task, −0,135 điểm % | −125,7 task, −0,786 điểm % | −0,013 / +0,075 giây |
| Google 2011 Extended, 12.674 task | +24,3 task, +0,254 điểm % | +8,7 task, +0,093 điểm % | +2,855 / +1,185 giây |

Chênh lệch trong bảng là trung bình qua ba seed trên cùng cửa sổ. Tập Alibaba giữ riêng gồm tám cửa sổ lấy từ trace gốc, bắt đầu sau tập cũ ít nhất một giờ theo thời gian trace. Job ID được kiểm tra tách biệt với ba tập Alibaba đã dùng trước đó. Phản hồi mở rộng so với phản hồi chuẩn thay đổi −6, +68 và −374 task trên tập giữ riêng tương ứng với seed 7, 19 và 42. Mức hụt ở seed 42 chi phối chênh lệch trung bình. Trên Google, cả hai cách tiếp nhận thêm task so với Hình 6 và có thời gian chờ dài hơn. Phản hồi mở rộng dùng 48.042 token, còn phản hồi chuẩn dùng 36.504 token. Nhóm giữ phản hồi chuẩn làm mặc định và đánh giá kết quả trong phạm vi ba lần tìm kiếm, với cùng dữ liệu kiểm tra ở mỗi seed.

Chạy `python -B -X utf8 tools/benchmark_expiry_feedback.py --rounds 6 --seed <seed>` để tạo cặp lượt API. Chạy `python -B -X utf8 tools/alibaba_feedback_holdout.py --study <thư_mục_lượt>` để chấm lại trên tập giữ riêng. Truyền các thư mục lượt đã hoàn tất cho `tools/summarize_expiry_feedback.py` để tạo bảng tổng hợp từ nhật ký. [Tổng hợp ba seed](datacenter/expiry_feedback/summary.json), [seed 7](datacenter/expiry_feedback/20261212T170504554860/result.json), [seed 19](datacenter/expiry_feedback/20261212T171135238555/result.json), [seed 42](datacenter/expiry_feedback/20261212T171401831333/result.json), [manifest tập giữ riêng](../datasets/manifests/alibaba2018_feedback_holdout.json).

## DeepSeek ngày 12/12/2026: đã hoàn tất (Google 50.000 task cũ)

Study **`fc6e98514566abca`**, protocol **`priority_search_v3`**, model **`deepseek-flash`**. Cấu hình: mục tiêu 1.200 task/lô, 12 máy, hạn chờ 300 giây, 8 đề xuất/lượt, seed 7/19/42 và hai chế độ. Mỗi lượt dùng 4.349 task train, 2.354 validation, 5.149 test chính. Cả hai chế độ được cấp heuristic bài báo làm chương trình ban đầu. Đây là cải tiến từ công thức có sẵn, khác benchmark cũ bắt đầu từ Best Fit.

Kế hoạch đóng băng trước chạy tại `datacenter/studies/fc6e98514566abca/plan.json`. Bản sao mã nguồn ở thư mục `source/` cùng study; `status.json` ghi `complete`. Không đổi mã hoặc chọn chương trình theo điểm test trong bộ này.

| Phương pháp | Tiếp nhận trung bình | Chờ TB | Chênh lệch tiếp nhận so với bài báo |
| --- | ---: | ---: | ---: |
| Best Fit | 77,1699% | 38,5353 giây | -1,9449 điểm phần trăm |
| Heuristic bài báo trong mô phỏng | 79,1148% | 35,7875 giây | 0 |
| DeepSeek có tiến hóa | 79,1375% | 35,9089 giây | +0,0226 điểm phần trăm |
| DeepSeek không tiến hóa | 79,0868% | 35,8925 giây | -0,0281 điểm phần trăm |

Các giá trị lấy trung bình đều giữa các cửa sổ test rồi giữa ba seed tìm kiếm. SD tỷ lệ tiếp nhận của tiến hóa là 0,0392 điểm phần trăm, không tiến hóa là 0,0427. Không coi các cửa sổ hoặc seed tìm kiếm là mẫu dữ liệu độc lập để suy diễn kiểm định.

| Seed | Chế độ | ID được chọn | Chênh lệch tiếp nhận | Chênh lệch chờ TB |
| --- | --- | ---: | ---: | ---: |
| 7 | evolution | 0, giữ công thức gốc | 0 | 0 giây |
| 19 | evolution | 5 | 0 | -0,1262 giây |
| 42 | evolution | 1 | +0,0679 điểm phần trăm | +0,4907 giây |
| 7 | no_evolution | 5 | +0,0170 điểm phần trăm | -0,0570 giây |
| 19 | no_evolution | 3 | -0,0333 điểm phần trăm | -0,1644 giây |
| 42 | no_evolution | 7 | -0,0679 điểm phần trăm | +0,5365 giây |

Chênh lệch tính so với heuristic bài báo trên cùng hash workload. Mọi lượt có 8/8 đề xuất hợp lệ: tổng 48 đề xuất, 48 phản hồi, 48 lần gọi HTTP, 76.809 token và khoảng 440 giây thực thi. 186 mục audit ở test chính/bổ sung đều hợp lệ. Quyết định chọn từng chương trình được lưu trước khi tính test.

Kết luận giới hạn: có tiến hóa nhỉnh hơn công thức bài báo về tỷ lệ tiếp nhận trong bộ mô phỏng này, nhưng chờ trung bình tăng 0,1215 giây và mức tăng tiếp nhận nhỏ. Đây là kết quả thăm dò trên tập công khai đã được xem trong phát triển, không phải bằng chứng vượt AlphaEvolve trên hạ tầng Google hoặc tái lập mức thu hồi tài nguyên 0,7%.

Tệp số liệu:

- `datacenter/benchmark_api_deepseek-flash_paper.json`: benchmark đầy đủ, gồm cấu hình và từng lượt.
- `datacenter/deepseek_vs_paper.json`: chênh lệch, biểu thức được chọn và trạng thái audit.
- `datacenter/benchmark_api.json`: bản tổng hợp Google 50k. `datacenter/benchmark.json` trỏ đến study hoàn tất gần nhất.
- `datacenter/studies/fc6e98514566abca/`: kế hoạch, checkpoint, trạng thái, mã nguồn và benchmark.

Demo dùng lượt tiến hóa seed 42 đã quy định trước: `20261212T074510_2cdc06d45c`. Trên cửa sổ bổ sung chọn bằng seed 90042, công thức mới nhận 535/1.186 task, heuristic bài báo nhận 534/1.186; cả hai qua audit. Cửa sổ này là minh họa bổ sung, không dùng để chọn seed demo hoặc thay số trung bình.

## Lượt Gemini ngày 11/12/2026: chưa hoàn tất benchmark

Model `gemini-2.5-flash-lite`, Google 2011, mục tiêu 1.200 task/lô, 12 máy, hạn chờ 300 giây, 8 đề xuất/lượt. Study `18b16852eaec16a6` của phiên bản mã trước khi bổ sung retry có hai lượt hoàn tất trong `datacenter/studies/18b16852eaec16a6/checkpoint.json`:

| Seed | Chế độ | Biểu thức hợp lệ mới / đề xuất | Tỷ lệ tiếp nhận test |
| --- | --- | --- | --- |
| 7 | evolution | 6/8 | 79,0497% |
| 7 | no_evolution | 4/8 | 79,2506% |

Best Fit trên cùng các lô đạt 77,1699%; heuristic bài báo đạt 79,1148%. Đây mới là một cặp seed, không phải trung bình ba seed và không đủ kết luận tiến hóa tốt hơn. Mỗi lượt lưu prompt, response API thật và summary riêng trong `artifacts/datacenter/<run_id>/`. Ứng viên sai biến vẫn được tính vào ngân sách.

Benchmark Gemini dừng vì HTTP 429. Sau khi sửa transport để thử lại tối đa ba lần cho 429/503, mã tạo study mới `ae4ac2b226350256`; lượt đầu cũng dừng vì 429 sau ba lần gọi. Không chuyển checkpoint cũ sang study mới. Riêng study Gemini chưa có benchmark hoàn chỉnh; các file tổng hợp hiện hành đã được cập nhật bằng bộ DeepSeek hoàn tất bên trên.

Khi hạn mức API cho phép, chạy lại lệnh benchmark API trong README dự án. Mã và cấu hình phải giữ nguyên để dùng lại checkpoint. Các lượt dở được giữ làm bằng chứng nhưng có thể cần gọi lại từ đầu lượt; số request của chúng không được tính vào summary của study hoàn tất sau này.

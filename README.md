# ACBS Quick Model L1: thư viện và API dự phóng nhanh BCTC

Phiên bản mô hình: **L1 v2.7.6** (chốt 03/12/2026). Gói này để team IT test và tích hợp vào luồng dự phóng tự động
(sub-agent). Phòng Phân tích cung cấp thư viện và API. Luồng gọi, lịch chạy và truy vấn GBQ do IT quản lý.

> Kết quả là dự phóng tự động từ lịch sử BCTC, **không phải khuyến nghị đầu tư**. Mọi đầu ra dùng đại trà phải kèm
> ghi chú này (`meta.disclaimer`).

## v2.7.6 (so với v2.7.5)

- **Công ty mẹ có công ty con niêm yết (holding v1.0)**, khai báo ở `quick_model/config/holdings.json`; hiện tại VIC
  (công ty con VHM 71,68%, VPL 81,68%, VEF 83,32%, VNB 65,33%). Dự phóng VIC = Σ mô hình L1 của công ty con có dữ liệu
  + phần còn lại (VIC − công ty con, bình quân 8 quý). Chỉ trừ công ty con có dữ liệu, cùng quý công bố mới nhất với VIC
  và đủ 8 quý thực tế; công ty con khác nằm trong phần còn lại (`meta.holding.excluded`, thông tin `HOLD-EXCL-01`).
  Phương pháp: `docs/phuong_phap/thiet_ke_cong_ty_me.md`.
- **Để trừ được công ty con, gửi BCTC của công ty con cùng request**: trong `statements` (bảng GBQ chứa dòng của cả
  VIC, VHM, VPL, VEF, VNB; thư viện tự lọc theo mã) hoặc `service.forecast(..., sub_frames={"VHM": {...}})`.
- Kết quả holding **chỉ có KQKD** (`meta.statements = ["IS"]`, cờ `holding_is_only`, `publishable = false`); chưa có
  bảng cân đối, lưu chuyển tiền tệ hợp nhất. `meta.method = "holding"`; `components` có meta / status của từng công ty
  con. Holding chưa nhận `overrides`. `service.forecast(..., holding=False)` chạy L1 trực tiếp như trước.
- **VHM chạy L1 bất động sản** (L1 BĐS v1.3; trước đây chạy L1 phi tài chính qua `ticker_family`).
- `meta.model_version` = `"L1 v2.7.6"`.

## v2.7.5 (so với v2.7.4)

- **Năm t+2 trở đi (các năm sau phần chạy theo quý) là kịch bản xu hướng tiếp diễn**, cho cả phi tài chính, bất động sản
  và ngân hàng: giả định xuất phát từ mức cả năm của năm quý cuối (cùng số tính ngược từ báo cáo quý), giữ nguyên ở năm
  đầu rồi hội tụ tuyến tính về default năm trong 4 năm. Trước đây năm đầu chạy theo năm nhảy thẳng về default năm, kết
  quả gãy đột ngột (vd STB: phí / dư nợ 1,77% → 0,73%, LNST 8,0 → 6,1 nghìn tỷ). Phần này để xem "nếu xu hướng tiếp tục
  thì lợi nhuận tới đâu", không phải dự báo bám thực tế; số năm hiện hành và năm sau (phần chạy theo quý) không đổi.
- Giả định năm của các năm này trong kết quả (`assumptions`) là giá trị hiệu lực, có `basis.handoff` (mức xuất phát,
  cách tính, trọng số từng năm).
- `meta.model_version` = `"L1 v2.7.5"`. Không đổi cấu trúc request / response.

## v2.7.4 (so với v2.7.3)

- **Ngân hàng: lợi suất TS sinh lãi, chi phí vốn và phí dịch vụ / dư nợ theo quý = bình quân có trọng số 5 quý gần
  nhất** (quý gần nhất trọng số 5, lùi dần về 1), bắt nhịp nhanh hơn khi các tỷ lệ này đổi hướng. Backtest 25 ngân hàng:
  phí dịch vụ WAPE quý tới 30,3% → 25,6%, năm kế tiếp 40,1% → 36,5%; NII 9,2% → 9,1%; LNTT + LNST công ty mẹ gần như
  không đổi. Lưu ý: khoản phí tăng vọt một lần được ngoại suy mạnh hơn trước.
- Template có thống kê quý không hỗ trợ thì báo lỗi (trước đây lặng lẽ dùng EMA).
- `meta.model_version` = `"L1 v2.7.4"`. Không đổi cấu trúc request / response; doanh nghiệp phi tài chính, bất động sản
  không đổi kết quả.

## v2.7.3 (so với v2.7.2)

- **Ngân hàng: ba tỷ lệ bám xu hướng gần hơn.** (1) Lợi suất TS sinh lãi và chi phí vốn theo quý = trung bình 4 quý
  gần nhất (thay EMA 8 quý); (2) chi phí tín dụng năm đi từ mức năm gần nhất về EMA 5 năm trong 4 năm (thay giữ EMA 5 năm
  phẳng); (3) CIR năm = năm gần nhất (thay EMA 5 năm). Trước đây NII, chi phí dự phòng và chi phí hoạt động cùng dự phóng
  cao rồi bù trừ nhau ở lợi nhuận. Backtest 25 ngân hàng, 2021Q4–2026Q2 (WAPE bình quân 5 kỳ): NII 10,1% → 9,2%; chi phí
  dự phòng 32,3% → 31,6%; chi phí hoạt động 11,9% → 10,9%; LNTT + LNST công ty mẹ gần như không đổi (16,9% → 17,0%),
  lệch tổng LNTT năm kế tiếp −5,7% → −4,8%.
- **Bất động sản (L1 BĐS v1.1): VHM, VIC dùng mô hình phi tài chính** khi gọi `family = "real_estate"`. Kết quả có
  `meta.family = "nonfinancial"`, `meta.requested_family = "real_estate"` và ghi chú `FAM-ROUTE-01`. Gọi các mã khác
  không đổi.
- `meta` có thêm khóa `requested_family` (nhóm do phía gọi truyền vào). `meta.model_version` = `"L1 v2.7.3"`. Không đổi
  cấu trúc request / response khác.

## v2.7.2 (so với v2.7.1)

- **Thêm nhóm bất động sản: `family = "real_estate"`** (L1 BĐS v1.0) cho mọi DN ngành "Bất động sản" (ICB), gồm phát
  triển dự án và KCN / cho thuê. Dùng **đúng bảng, cột GBQ và cấu trúc kết quả của `nonfinancial`** (không cần truy vấn
  riêng); chỉ khác cách dự phóng doanh thu (theo tín hiệu người mua trả tiền trước, tồn kho, hồi về trung bình; không mùa
  vụ) và biên gộp (bình quân theo trọng số doanh thu). Kết quả có thêm ghi chú `RE-CLS-01` (thông tin: nhóm phát triển dự
  án hay KCN / cho thuê). Spec: `docs/phuong_phap/L1_bat_dong_san.md`.
  - Backtest 79 mã BĐS, 2021Q4–2026Q2 (WAPE, so với dùng `nonfinancial`): LNST công ty mẹ cả năm đứng đầu năm 56,0% →
    44,8%; năm kế tiếp 116,6% → 77,2%; doanh thu năm kế tiếp 46,5% → 35,5%; tỷ lệ "có thể công bố" 72,9% → 88,0%.
  - Hạn chế: sai số của DN điển hình ở doanh thu quý tới cao hơn (trung vị 40,5% → 47,2%); lãi thanh lý công ty con /
    dự án (VHM, VIC) không dự phóng được nên lợi nhuận vẫn thiên thấp. Nên hiển thị `flags`, `issues` cạnh số.
- **Phi tài chính: lãi suất vay quý bỏ quan sát cũ hơn 4 quý** (dùng lãi suất năm). Sửa ca lãi vay bùng nổ khi DN
  không còn nợ nhiều năm nhưng mô hình phát sinh vay tự động (PTL: lãi suất quý lấy từ 2017Q4, 1.299%/năm). Chỉ đổi kết
  quả của DN có quan sát lãi suất cũ (34/567 DN trong backtest); các DN khác giữ nguyên.
- `meta.model_version` = `"L1 v2.7.2"`. API nhận thêm `family = "real_estate"`; không đổi cấu trúc request / response.

## v2.7.1 (so với v2.7.0)

- **Suy ra quý riêng lẻ thiếu của IS và CF từ số lũy kế.** Lỗi nguồn: có Q1, Q2, Q4 nhưng quý 3 chỉ có số lũy kế 9 tháng (`LENGTH_REPORT = 9`), như BID 2025, làm chuỗi quý đứt và mô hình không dự phóng được các quý sau. Nay quý thiếu được suy ra khi chỉ còn một ẩn số: quý 3 = 9T − 6T (hoặc 9T − Q1 − Q2), quý 4 = cả năm − 9T, quý 2 = 6T − Q1... Dòng suy ra có cờ `derived`, và `issues` có ghi chú `quarter_derived` (nêu công thức, và nếu gồm số chưa kiểm toán). Chỉ IS và CF (số dư BS không suy ra được); mã theo cổ phiếu (EPS) để trống; ô nguồn trống cho kết quả trống; không bao giờ ghi đè quý đã công bố. Kiểm tra `coverage` ghi mức thông tin thay vì cảnh báo cho quý đã suy ra.
- **Chênh lệch nhỏ giữa tổng tài sản báo cáo và các dòng đã gán không còn chặn (dòng chưa phân loại).** Lỗi nguồn FIIN 2026Q1: tài sản sinh học (`BSA290`, `BSA294`) để trống nhưng đã nằm trong tổng ngắn hạn và dài hạn, làm 25 doanh nghiệp (như HPG) bị chặn `unmapped_balance`. Nay (1) nếu tổng nhóm cha (BSA1, BSA23) lớn hơn các dòng con và đúng một dòng con có ô nguồn trống, phần chênh được gán cho dòng đó (cảnh báo `blank_filled_from_parent`, chênh đến 30% tổng tài sản; nguyên nhân đã xác định); (2) chênh lệch còn lại đến 10% tổng báo cáo, hai chiều, gom vào dòng `unclassified_assets` (hoặc `unclassified_resources`; cảnh báo `unclassified_balance`). Số dư giữ nguyên các kỳ dự phóng, không ảnh hưởng dòng tiền hay lợi nhuận; ngoài các trường hợp trên vẫn là lỗi chặn. Dòng chỉ hiện trong bảng BS khi có số dư.
- Chạy theo quý chỉ khi có đủ cùng quý năm trước của các quý dự phóng năm đầu (gốc tăng trưởng doanh thu); thiếu thì chạy theo năm như trước, không để lỗi CAL-03 chặn (xảy ra khi quý suy ra làm chuỗi quý đứt đoạn, như DTG 2023).
- Doanh nghiệp không thiếu quý trong nguồn không đổi kết quả.

## v2.7.0 (so với v2.6.9)

- **Thiếu vốn nhỏ không còn là cảnh báo (phi tài chính).** Thiếu hụt tiền dưới 10% tổng tài sản cùng kỳ được xem là vay vốn lưu động ngắn hạn thông thường: chỉ ghi nhận `funding_gap_minor` (mức thông tin), không chặn `publishable`. Trên 10% mới là cảnh báo `funding_gap` và `flags` có `funding_gap`.
- Thêm `status.funding_gap_material`, `status.funding_gap_ratio_max`, `status.first_material_gap_period`. `feasible` giữ nguyên nghĩa (có hay không có funding gap). Ngân hàng giữ nguyên. Không đổi số dự phóng.

## v2.6.9 (so với v2.6.8)

- **Sửa lỗi tài sản cố định âm (HHS; 23 doanh nghiệp từng bị chặn).** Khấu hao không vượt giá trị còn lại (TSCĐ đầu kỳ + capex); nếu bị chặn, TSCĐ về 0 và có cảnh báo `dep_capped`. Capex/doanh thu mặc định có sàn 0: năm bán ròng tài sản (capex âm) không còn làm mốc đầu của đường mặc định (ghi `floored_periods` trong cơ sở default).
- Doanh nghiệp đang chạy bình thường không đổi kết quả do thay đổi khấu hao; chỉ các mã có capex mặc định âm thay đổi do sàn 0. Không đổi cấu trúc API.

## v2.6.8 (so với v2.6.7)

- **Thêm `status.usable` và `status.flags`** cho agent. `usable = true` khi có kết quả và không có lỗi chặn, kể cả khi thiếu vốn hay LNST âm; `flags` liệt kê `funding_gap`, `not_balanced`, `negative_earnings`. `publishable` giữ nguyên nghĩa (dùng để quyết định công bố). Không đổi số dự phóng.
- Thiếu vốn **không bao giờ** làm thư viện hay API trả lỗi: mô hình vẫn trả kết quả kèm `feasible = false`, `funding_gap_max`, `first_gap_period`. Hướng dẫn ngắn: `docs/HUONG_DAN_NHANH_AGENT.md`.

## v2.6.7 (so với v2.6.6)

- **Ngân hàng:** CIR theo quý = trung bình 4 quý gần nhất (`quarter_stats.cir`, λ = 1), thay 0,65 × EMA 8 quý + 0,35 × EMA 5 năm. Chi phí hoạt động hết bị dự phóng cao hơn thực tế khoảng 10%; LNST ngân hàng năm tới WAPE 18,3% → 15,7% (25 NH). Phi tài chính không đổi.
- Chỉ đổi cấu hình template, không đổi API.

## v2.6.6 (so với v2.6.5)

- **Phi tài chính:** lãi suất vay mặc định của quý = lãi suất quý gần nhất (`quarter_stats.interest_rate`), thay 0,65 × EMA 8 quý + 0,35 × năm. Lãi vay 1 quý tới sát thực tế hơn (WAPE 20,1% → 14,5% trên mẫu 120 DN); lợi nhuận gần như không đổi.
- **Ngân hàng:** chi phí tín dụng đi theo quý = 0,65 × trung bình 4 quý + 0,35 × default năm (trước đây chỉ theo năm). Chi phí dự phòng và LNST quý tới sát hơn; LNST năm tới kém hơn khoảng 1,4 điểm % trên mẫu 25 NH.
- Chỉ đổi cấu hình template, không đổi API.

## v2.6.5 (so với v2.6.4)

- **Sửa lỗi override theo năm:** trước đây sửa một năm của một giả định (ví dụ tăng trưởng doanh thu 2027) làm mọi năm
  còn lại của giả định đó cũng thành mục tiêu năm, nên năm đã có quý thực tế bị ép về số mặc định (doanh thu Q4 và cả
  năm 2026 giảm khi chỉ sửa 2027). Nay chỉ các năm override khác default mới là số analyst nhập
  (`basis["override_years"]`, suy ra ở `resolve`); các năm còn lại giữ default. Áp dụng cho mọi giả định, cả phi tài chính
  và ngân hàng. Mô hình mặc định (không override) không đổi.

## v2.6.4 (so với v2.6.3)

- **Ngân hàng:** default `inv_securities_growth` = `min(EMA 5 năm YoY CK đầu tư, deposit_growth cùng năm)`; theo quý không
  vượt `deposit_growth` cùng quý (cấu hình `quarterly_engine.caps`, bỏ qua khi analyst nhập số). Sửa ánh xạ dòng CK đầu tư
  trong `bs_lines.csv` (`inv_securities_growth`). Phi tài chính (L1 v2.6.3) không đổi.
- **Sửa lỗi:** chia cho 0 / `inf` trong `hybrid.py` (chi phí biến đổi khi doanh thu quý ≤ 0, tăng trưởng năm ≤ −100%, nền
  doanh thu ≤ 0 → quý đó để trống); `PerformanceWarning` ở `raw_loader.py` khi bảng có hàng trăm mã BCTC.

## 1. Gói này làm gì

Nhận BCTC thô của **một mã**, đúng bảng và cột GBQ, rồi trả về:

- Ba báo cáo dự phóng (kết quả kinh doanh, cân đối, lưu chuyển tiền tệ với phi tài chính) cùng các lịch phụ trợ.
  - Theo năm: 5 năm lịch sử và 1–10 năm dự phóng (mặc định 5).
  - Theo quý: 8 quý lịch sử và các quý dự phóng đến hết năm sau.
- Tỷ lệ chính, giả định đã dùng (kèm nguồn), cảnh báo, các khoản bất thường đã tự loại, trạng thái "có thể công bố".
- Giải thích từng ô: công thức, yếu tố, đóng góp vào thay đổi.

| Nhóm BCTC | `family` | Trạng thái |
|---|---|---|
| Phi tài chính | `nonfinancial` | Dùng được (trừ ngành bất động sản) |
| Bất động sản | `real_estate` | Dùng được (từ v2.7.2); cùng dữ liệu đầu vào với `nonfinancial` |
| Ngân hàng | `bank` | Dùng được |
| Chứng khoán, bảo hiểm | — | Chưa hỗ trợ |

Mô hình tất định: cùng dữ liệu và cùng tham số luôn ra cùng kết quả. Gói không gọi BigQuery, không ghi file và không
giữ trạng thái giữa các lần gọi.

## 2. Cấu trúc thư mục

```
acbs_quick_model_v2.7.6/
├── README.md
├── pyproject.toml
├── quick_model/               engine + cấu hình mô hình (quick_model/config)
│   └── service.py             điểm vào duy nhất cho phía tích hợp
├── quick_model_api/app.py     REST API (FastAPI)
├── docs/
│   ├── HOP_DONG_DU_LIEU.md    lấy gì từ GBQ
│   ├── HUONG_DAN_THU_VIEN.md  dùng trong Python
│   ├── HUONG_DAN_API.md       endpoint, request, response, triển khai
│   ├── HUONG_DAN_NHANH_AGENT.md  khi nào dùng kết quả: status.usable, flags, publishable
│   ├── KET_QUA.md             ý nghĩa từng phần kết quả, trạng thái, mã cảnh báo
│   └── phuong_phap/           spec mô hình (công thức, giả định, lịch sử phiên bản)
├── examples/
│   ├── data/hpg, data/nlg, data/tcb  dữ liệu mẫu (BCTC công khai, đúng định dạng GBQ; NLG: bất động sản)
│   └── request_tcb_*.json     request API chạy được ngay
└── tests/                     kiểm tra gói (gồm khóa bản chốt L1)
```

Không có trong gói: dashboard, công cụ truy vấn GBQ / sinh SQL, backtest, report.

## 3. Cài đặt

Cần **Python 3.10–3.13** (pandas 2.x chưa có bản cài sẵn cho Python mới hơn; trên Windows dùng `py -3.12` nếu máy có
nhiều bản).

```bash
python -m venv .venv
```

Kích hoạt môi trường: Windows `.venv\Scripts\activate`, Linux/macOS `source .venv/bin/activate`. Sau đó cài gói:

```bash
pip install -e ".[api,test]"
```

Chỉ cần thư viện thì `pip install -e .` là đủ (phụ thuộc duy nhất là pandas).

Kiểm tra cài đặt:

```bash
python -m pytest -q
```

Mọi test phải qua (khoảng 15 giây).

## 4. Dùng nhanh

**Thư viện** (chi tiết ở `docs/HUONG_DAN_THU_VIEN.md`):

```python
from quick_model import service as S

out = S.forecast("HPG", "nonfinancial", folder="examples/data/hpg", years=3)
# bất động sản: out = S.forecast("NLG", "real_estate", folder="examples/data/nlg", years=3)
print(out.status["ok"], out.status["publishable"])
print(out.annual[["line_id", "label", "2025 A", "2026 F"]].head())
print(out.explain("npat_parent", "2026")["headline"])
payload = out.to_dict()   # JSON
```

**API** (chi tiết ở `docs/HUONG_DAN_API.md`):

```bash
uvicorn quick_model_api.app:app --port 8000
```

```bash
curl -X POST http://localhost:8000/v1/forecast -H "Content-Type: application/json" -d @examples/request_tcb_forecast.json
```

Tài liệu tương tác ở `http://localhost:8000/docs`.

## 5. Lưu ý khi dùng đại trà

- **Mức sai số kỳ vọng.** Khi chạy thử trên quá khứ (209 DN phi tài chính, 18 ngân hàng, 2022–2026), ở năm bình thường:
  - doanh thu cả năm của một DN điển hình lệch khoảng 11%, lợi nhuận cả năm khoảng 30%;
  - tổng lợi nhuận cả nhóm lệch khoảng 20%;
  - lợi nhuận ngân hàng lệch khoảng 16%.

  Năm ngành đảo chiều lệch nhiều hơn. Xem `docs/phuong_phap/`.
- **Chỉ đưa ra ngoài khi `status.publishable = true`.** Ngược lại thì đọc `issues`.
- **Bất động sản dùng `family = "real_estate"`**, không dùng `nonfinancial`. Sai số BĐS lớn hơn phi tài chính thường (LNST công ty mẹ cả năm ~45%, năm kế tiếp ~77% WAPE); lãi thanh lý công ty con / dự án không dự phóng được. Thận trọng với DN có sự kiện riêng lớn (M&A, tái cấu trúc, ngừng hoạt động).
- **Năm sau kém chính xác hơn năm đang chạy.**
- **Dữ liệu GBQ là bản cập nhật cuối**, không phải số tại thời điểm công bố.

## 6. Phiên bản và thay đổi

- `meta.model_version` và `/health` đều trả `"L1 v2.7.6"`.
- L1 phi tài chính và L1 bất động sản đã khóa. Nếu `quick_model/config` bị sửa, `tests/test_l1_frozen.py` sẽ báo lỗi.
- Chỉ Phòng Phân tích được đổi phương pháp, và mỗi lần đổi đi kèm phiên bản mới. Team IT không sửa cấu hình mô hình.

## 7. Báo lỗi khi test

Gửi kèm:
- mã, `family`, tham số request;
- `meta` và `status` của kết quả, hoặc thông báo lỗi 422;
- nếu nghi lỗi do dữ liệu: các dòng GBQ đã gửi.

Không gửi thông tin khách hàng hay thông tin đăng nhập.

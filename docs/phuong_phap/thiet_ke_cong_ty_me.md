# Template công ty mẹ có công ty con niêm yết (holding) — v1.0 (thư viện v2.7.6)

| | |
|---|---|
| Trạng thái | v1.0 (owner 2026-12-03, thư viện v2.7.6). Bước 1: chỉ kết quả kinh doanh (KQKD). Bảng cân đối, lưu chuyển tiền tệ của công ty mẹ hợp nhất chưa dựng (bước 2) |
| Phạm vi | Mã khai báo trong `config/holdings.json`. Hiện tại: VIC (công ty con VHM, VPL, VEF, VNB) |
| Code | `quick_model/holding.py`; định tuyến ở `service.forecast` |
| Test | `tests/test_holding.py` |
| Nghiên cứu, backtest | `demo_test/backtest/exp/lumpy.py`, `demo_test/backtest/exp/holding_bt.py` |

Không phải khuyến nghị đầu tư. Số hợp nhất là tổng cơ học của mô hình L1 các công ty con và phần còn lại chạy theo mức,
không phải mô hình chi tiết của analyst.

## 1. Lý do

VIC là tập đoàn đa ngành: BCTC hợp nhất gồm VHM (sở hữu 71,68%) có doanh thu, biên gộp dồn cục theo đợt bàn giao / bán
buôn, cộng các mảng công nghiệp, dịch vụ có biên gộp âm. L1 chạy thẳng trên số hợp nhất không tách được hai phần này: biên
gộp hợp nhất đổi theo cơ cấu, kéo theo LNST mẹ năm kế tiếp sai số 150–165% (WAPE, backtest walk-forward quý gốc
2021Q4–2025Q4). Dự phóng từng công ty con niêm yết bằng mô hình của chính nó, phần còn lại chạy theo mức, giảm mạnh sai số
lợi nhuận (mục 5).

## 2. Cấu hình (`config/holdings.json`)

```json
{"VIC": {"family": "nonfinancial", "residual": {"window_quarters": 8},
         "subsidiaries": [{"ticker": "VHM", "family": "real_estate", "share": 0.7168, "as_of": "2026-12-03", "source": "owner"}, ...]}}
```

- `share`: tỷ lệ sở hữu của công ty mẹ (lợi ích kinh tế) tại `as_of`, do owner / analyst nhập, có nguồn. Không tự suy từ
  BCTC (dữ liệu không có).
- `family`: nhóm BCTC của công ty con (VHM: L1 BĐS; VPL: L1 phi tài chính). VEF, VNB: khai báo trước, chưa có dữ liệu.
- Chỉ khai báo **công ty con** (hợp nhất toàn bộ). Công ty liên kết (vd VRE với VIC, owner 2026-12-03) không trừ: phần lãi
  của VIC trong công ty liên kết nằm ở dòng lãi/lỗ công ty liên kết, liên doanh, thuộc phần còn lại. Dữ liệu khớp: lãi
  công ty liên kết của VIC gần 0 đến 2023, 0,1–0,6 nghìn tỷ/quý từ 2024Q4 (cửa sổ 8 quý hiện tại đã cùng định nghĩa).
- Mô hình của công ty con là L1 mặc định của chính nó (giả định default, không ghi đè), giống hệt khi chạy riêng mã đó.

## 3. Công thức

Ký hiệu: P = công ty mẹ hợp nhất, Sᵢ = công ty con i được trừ, sᵢ = tỷ lệ sở hữu. Theo từng quý, từng dòng KQKD x:

- Dòng toàn bộ (doanh thu, giá vốn, lợi nhuận gộp, chi phí, LNTT, thuế, LNST): **R(x) = P(x) − Σᵢ Sᵢ(x)** (hợp nhất 100%).
- LNST cổ đông công ty mẹ: **R(mẹ) = P(mẹ) − Σᵢ sᵢ × Sᵢ(mẹ)**.
- LNST cổ đông không kiểm soát: **R(KKS) = P(KKS) − Σᵢ [Sᵢ(KKS) + (1 − sᵢ) × Sᵢ(mẹ)]**.

R là "phần còn lại": các mảng chưa tách (công ty con chưa có dữ liệu, công ty con không niêm yết) và bút toán hợp nhất
(loại trừ giao dịch nội bộ, phân bổ chênh lệch giá trị hợp lý, lợi thế thương mại).

Dự phóng:

- Công ty con: dự phóng L1 của Sᵢ (cùng số năm).
- Phần còn lại: mỗi dòng của mỗi quý dự phóng = **bình quân 8 quý thực tế gần nhất của R** (`window_quarters`); năm chạy
  theo năm = 4 × mức đó. Không tăng trưởng, không mùa vụ, không loại khoản bất thường (bước 1): bình quân 8 quý làm mờ
  khoản lẻ. Do bình quân là tuyến tính, các dòng tổng (LNTT = …) vẫn khớp từ các dòng con.
- Hợp nhất dự phóng: **P̂(x) = Σᵢ Ŝᵢ(x) + R̂(x)**; mẹ: Σᵢ sᵢ × Ŝᵢ(mẹ) + R̂(mẹ); KKS: Σᵢ [Ŝᵢ(KKS) + (1 − sᵢ) × Ŝᵢ(mẹ)] + R̂(KKS).
  Kiểm: mẹ + KKS = LNST.
- Năm hiện hành = quý đã công bố của P + quý dự phóng. Năm sau phần quý: tổng các năm của công ty con + 4 × R̂.

Tỷ lệ sở hữu hiện tại được áp cho toàn bộ lịch sử khi tính R(mẹ), R(KKS) (gần đúng, công bố). Với bình quân, kết quả gần
như không nhạy với sᵢ: phần đổi ở công ty con được bù ở R (thử 66% / 71% / 75%: LNST mẹ VIC lệch ≤ 0,5 nghìn tỷ/năm).

## 4. Điều kiện trừ một công ty con (chỉ trừ DN có dữ liệu)

Công ty con chỉ được trừ khi đủ cả:

1. Có dữ liệu BCTC trong đầu vào (cùng `frames` hoặc `sub_frames[mã]`).
2. Mô hình L1 của nó chạy được (không lỗi chặn).
3. Quý công bố mới nhất trùng quý công bố mới nhất của công ty mẹ, cùng năm gốc.
4. Có số thực tế đủ `window_quarters` quý gần nhất (để R cùng định nghĩa trong cả cửa sổ).

Không đạt: công ty con nằm trong phần còn lại; ghi rõ trong `meta.holding.excluded` (mã, lý do) và thông tin
`HOLD-EXCL-01`. Khi team IT có đủ dữ liệu (VEF, VNB), công ty con tự được trừ, không phải sửa code.
Không còn công ty con nào được trừ: chạy L1 trực tiếp của công ty mẹ (như khi tắt holding), cảnh báo `HOLD-NONE-01`.

## 5. Căn cứ (backtest walk-forward VIC, WAPE)

Quý gốc 2021Q4–2025Q4 (năm có đủ 4 quý thực tế, 12 quan sát mỗi kỳ; chỉ trừ VHM, tỷ lệ 71%):

| Cách | LNST mẹ năm hiện hành | LNST mẹ năm kế tiếp | LNTT năm kế tiếp | Doanh thu năm kế tiếp |
|---|---|---|---|---|
| L1 phi tài chính trực tiếp | 88,4% | 152,3% | 101,8% | 34,8% |
| L1 BĐS trực tiếp | 56,7% | 164,7% | 80,1% | 34,3% |
| VHM L1 BĐS + R bình quân 4 quý | 41,3% | 82,2% | 57,9% | 37,2% |
| **VHM L1 BĐS + R bình quân 8 quý (chọn)** | **31,0%** | **69,0%** | **53,5%** | 38,9% |

Doanh thu không cải thiện (phần còn lại tăng nhanh, bình quân không bắt được); lợi nhuận cải thiện rõ. Mẫu nhỏ, chưa có năm
2026: bằng chứng định hướng.

## 6. Đầu ra

`service.forecast(ticker, ...)` với mã khai báo holding (mọi family yêu cầu) trả `quick_model.holding.HoldingOutput` (cùng giao diện `ForecastOutput`: meta, status, annual, quarterly, assumptions, issues, one_offs, explain, to_dict):

- `annual`, `quarterly`: chỉ các dòng KQKD (statement IS) của mẫu công ty mẹ; cột như L1 ("2025 A", "9T2026 A",
  "2026 F", "2026Q3 A", "2026Q4 F").
- `meta.method = "holding"`, `meta.holding`: công ty con đã trừ (mã, tỷ lệ, family, nguồn), bị loại (lý do), cửa sổ phần
  còn lại; `meta.statements = ["IS"]`.
- `components`: {mã con: ForecastOutput} và `residual` (bảng R lịch sử + dự phóng theo quý / năm).
- `assumptions`: tỷ lệ sở hữu (nguồn `analyst`) và cửa sổ phần còn lại (`explicit_policy`).
- `status.flags` có `holding_is_only`; `status.publishable = False` (chưa có BS hợp nhất); `usable` theo kết quả.
- `explain(line, period)`: giá trị = Σ đóng góp công ty con (đã nhân tỷ lệ với dòng mẹ / KKS) + phần còn lại (+ quý đã công bố của năm hiện hành).
- `ratios` trống, `one_offs` trống (bước 1).
- `holding=False` trong `service.forecast` chạy L1 trực tiếp của công ty mẹ (so sánh, backtest).

## 7. Giới hạn, bước tiếp

- Bước 2: bảng cân đối hợp nhất = Σ BS công ty con + BS phần còn lại (giữ số dư, công bố), chuyển 1 − sᵢ vốn chủ con sang
  KKS; cần phương pháp khai báo cho tiền của phần còn lại (không cân ẩn).
- Tăng trưởng cho doanh thu phần còn lại; loại khoản bất thường trên R.
- Tỷ lệ sở hữu theo thời gian (khi có dữ liệu).

## 8. Lịch sử quyết định

| Ngày | Quyết định |
|---|---|
| 2026-12-03 | Owner: VRE nay chỉ là công ty liên kết của VIC: không khai báo trong `subsidiaries`; phần lãi liên kết nằm trong phần còn lại (dòng lãi/lỗ công ty liên kết). Mô hình riêng cho công ty liên kết (tỷ lệ × LNST dự phóng) để sau, khi cần |
| 2026-12-03 | Owner: VIC dự phóng = tổng các công ty con − phần còn lại (VIC sở hữu VHM 71,68%, VPL 81,68%, VEF 83,32%, VNB 65,33%); chỉ trừ công ty con có dữ liệu (local chưa có VEF, VNB). VHM về lại L1 BĐS (L1 BĐS v1.3). Chọn cửa sổ 8 quý cho phần còn lại theo backtest (mục 5). Bước 1 chỉ KQKD. **Holding v1.0** trong thư viện v2.7.6 |

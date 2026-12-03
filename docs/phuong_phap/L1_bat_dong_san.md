# Mô hình L1 bất động sản — bản chốt v1.3 (thư viện v2.7.6)

| | |
|---|---|
| Trạng thái | **Chốt** v1.3 (owner 2026-12-03, thư viện v2.7.6): VHM về lại L1 BĐS (bỏ khỏi `ticker_family`); VIC dự phóng bằng template công ty mẹ (holding, `config/holdings.json`, docs/thiet_ke_cong_ty_me.md), L1 trực tiếp của VIC (`holding=False`) vẫn là phi tài chính. v1.2 (owner 2026-12-03, thư viện v2.7.5): kế thừa L1 phi tài chính v2.7.5 — năm t+2 trở đi là kịch bản xu hướng tiếp diễn (`quarterly_engine.handoff`, docs/L1_phi_tai_chinh.md mục 8). v1.1 (owner 2026-12-02, thư viện v2.7.3): VHM, VIC chạy L1 phi tài chính (`ticker_family` trong template, mục 1). v1.0 (owner 2026-12-02, thư viện v2.7.2): một L1 cho mọi DN ngành BĐS (phát triển dự án, KCN / cho thuê); doanh thu theo mô hình tín hiệu ½ log + ½ mức; biên gộp bình quân theo trọng số doanh thu; lãi suất quý bỏ quan sát cũ hơn 4 quý. Phần còn lại kế thừa L1 phi tài chính v2.7.2 |
| Phạm vi | `family = real_estate`: DN ngành "Bất động sản" (ICB), `com_type_code = CT`. Cùng mẫu BCTC, bảng GBQ, manifest và danh mục dòng với phi tài chính |
| Nguồn cấu hình | `config/templates/real_estate/template.json` (`extends: nonfinancial`, `base_family: nonfinancial`) |
| Code | `quick_model/families/real_estate/` (family, chỉ số, phân nhóm, stat default `signal_growth` / `wavg_decay`, builder doanh thu quý `ttm_signal`) |
| Khóa | `tests/test_l1_frozen.py::test_l1_real_estate_is_frozen` (vân tay toàn bộ phần tính toán của template) |
| Nghiên cứu, backtest | `docs/nghien_cuu_bds_L1.md`, `research/real_estate/`, dashboard `demo_test/dashboard_bds/` |

Không phải khuyến nghị đầu tư, định giá hay mô hình thay analyst. BCTC không có số bán hàng (presales) hay lịch bàn
giao, nên L1 BĐS là mức sàn: độ chính xác thật cho DN phát triển dự án cần L2 do analyst nhập.

## 1. Khác gì L1 phi tài chính

| Khoản mục | L1 phi tài chính v2.7.2 | L1 BĐS v1.0 |
|---|---|---|
| Doanh thu năm | YoY gần nhất hội tụ về min(EMA 5 năm, 8%) trong 5 năm | Mô hình tín hiệu (mục 2); các năm sau hồi về trung bình 3 năm |
| Doanh thu quý | 0,50 QoQ mùa vụ + 0,15 YoY + 0,35 năm; neo cùng quý năm trước | Mức 4 quý tới chia theo số ngày, không mùa vụ, không neo |
| Biên gộp năm | Gần nhất hội tụ về EMA 5 năm trong 4 năm | Neo = Σ LN gộp / Σ doanh thu 5 năm; năm k = neo + (gần nhất − neo) × 0,5ᵏ |
| Biên gộp quý | TTM + 0,25 × quán tính quý gần nhất; neo năm trước | Σ LN gộp / Σ doanh thu 12 quý; không quán tính, không neo |
| Lãi suất vay quý | Quý gần nhất; v2.7.2: bỏ quan sát cũ hơn 4 quý | Như phi tài chính v2.7.2 |
| Mã dùng L1 phi tài chính (v1.1; v1.3: chỉ còn VIC) | | `ticker_family`: VIC (v1.1: VHM, VIC). `service.forecast(..., "real_estate")` chạy L1 phi tài chính cho các mã này, `meta.family = nonfinancial`, `meta.requested_family = real_estate`, thông tin `FAM-ROUTE-01` |
| Mọi khoản khác | | Giữ nguyên (DT tài chính, chi phí, vốn lưu động, TSCĐ, cân vay, thuế, CĐKKS, khoản bất thường) |

Lý do: doanh thu BĐS ghi nhận theo đợt bàn giao, dồn cục và mùa vụ không ổn định; L1 phi tài chính ngoại suy đà của
quý bàn giao lớn (nhóm phát triển dự án: doanh thu năm kế tiếp lệch tổng +47% trước khi sửa) và neo về cùng quý năm trước.

## 2. Doanh thu

Tại quý gốc t (TTM = tổng doanh thu 4 quý liên tục đến t; theo năm: doanh thu năm):

Mức doanh thu năm của 4 quý tới = TTM × m, m = ½ × exp(c₁ + Σ b₁ᵢ xᵢ) + ½ × (c₂ + Σ b₂ᵢ xᵢ)

| Yếu tố xᵢ (chỉ số) | Công thức | Thành phần log (b₁) | Thành phần mức (b₂) |
|---|---|---|---|
| Hằng số | | −0,0321 | 1,2073 |
| `re_adv_change` | (Người mua trả trước BSA58 + BSA170, cuối t − cùng kỳ năm trước) / TTM | 0,4937, cắt [−0,549; 0,894] | 0,6748, cắt [−0,822; 2,306] |
| `re_inventory_growth` | log(Tồn kho gộp BSA16 / cùng kỳ năm trước) | 0,2376, cắt [−1,002; 1,054] | 0,1453, cắt [−1,613; 1,887] |
| `re_revenue_vs_mean3` | log(TTM / bình quân TTM của t, t−4, t−8) | −0,2410, cắt [−1,072; 0,647] | −0,4850, cắt [−1,636; 0,787] |
| Cắt kết quả | | g ∈ [−1,180; 1,211] | m ∈ [0,136; 6,631] |

- **Thành phần log** fit log(Σ 4 quý tới / TTM): dự phóng trung vị, sát cho DN điển hình nhưng thấp có hệ thống khi
  doanh thu dồn cục. **Thành phần mức** fit Σ 4 quý tới / TTM: giá trị kỳ vọng, bắt mặt bằng mới của DN lớn (VHM 2025Q4)
  nhưng lệch nhiều hơn với DN nhỏ. Owner chọn trung bình hai thành phần (2026-12-02).
- Yếu tố thiếu = 0 (trung tính). Yếu tố cắt theo khoảng của mẫu fit (log: p5–p95; mức: p2–p98).
- **Khối 4 quý sau** và các năm chạy theo năm: m = exp(−0,0097 − 0,2810 × log(mức / bình quân 3 mức gần nhất)),
  cắt g ∈ [−1,801; 1,894]: chỉ còn hồi về trung bình trên đường doanh thu dự phóng.
- Mỗi quý = mức × số ngày của quý / 365. Giá trị giả định `revenue_yoy_growth` của quý = doanh thu quý / cùng quý năm
  trước − 1, nên method L1 (tăng trưởng so cùng kỳ) tái tạo đúng doanh thu quý.
- Hệ số fit trên 79 mã ngành BĐS (`demo_test/corp_list.csv`), mọi quý gốc có 12 quý liên tục đến 2025Q3 (log: n =
  2.577, 78 mã; mức: n = 2.768, 79 mã), `research/real_estate/fit_signals.py`, `fit_level.py`. Hệ số fit walk-forward
  ổn định qua các năm gốc 2021–2025.
- Đã thử, không chọn: yếu tố mức / YoY / QoQ của doanh thu (quý gần nhất, mức 2 quý, cùng quý năm trước, YoY của TTM):
  không cải thiện ở cả dạng log lẫn dạng mức; doanh thu = k × tiền trả trước; vòng quay tồn kho.
- Analyst ghi đè số năm: như phi tài chính (mục tiêu năm, phần chênh dồn vào quý còn lại).

## 3. Biên gộp

- Năm (stat `wavg_decay`): neo = Σ LN gộp / Σ doanh thu của 5 năm gần nhất có doanh thu dương; năm k = neo + (năm gần
  nhất − neo) × 0,5ᵏ. Năm bàn giao lớn có trọng số lớn hơn.
- Quý: Σ LN gộp / Σ doanh thu 12 quý gần nhất (`quarter_stats.gross_margin`: ttm_momentum, cửa sổ 12, φ = 0, λ = 1).
  Bỏ quán tính quý gần nhất: làm nhóm phát triển dự án kém đi (WAPE LN gộp quý còn lại 29,7% → 38,6%).

## 4. Phân nhóm (chỉ công bố)

`RE-CLS-01` (thông tin): trung vị 12 quý gần nhất; KCN / cho thuê nếu doanh thu chưa thực hiện (BSA167 + BSA76) ≥ 8%
tổng TS, hoặc BĐS đầu tư ≥ 15% và tồn kho < 25%; còn lại là phát triển dự án. Không đổi phương pháp.

## 5. Backtest

Walk-forward, quý gốc 2021Q4–2026Q2, 79 mã, 1.501 lần chạy; hệ số doanh thu fit lại tại từng quý gốc chỉ trên mục tiêu
đã quan sát trước gốc (biến thể `re6_wf`). So với L1 phi tài chính v2.7.1 trên cùng tập. WAPE / sai số trung vị / lệch tổng:

| Chỉ tiêu | Kỳ | n | L1 phi tài chính | **L1 BĐS v1.0** |
|---|---|---|---|---|
| Doanh thu | Quý tới | 1.430 | 43,6 / 40,5 / −8% | **38,5 / 47,2 / −2%** |
| Doanh thu | Cả năm, đầu năm | 302 | 31,9 / 31,6 / −9% | **26,8 / 34,9 / −3%** |
| Doanh thu | Cả năm, sau Q2 | 302 | 27,4 / 21,2 / −8% | **20,6 / 20,7 / −11%** |
| Doanh thu | Năm kế tiếp | 904 | 46,5 / 50,2 / −9% | **35,5 / 43,8 / −15%** |
| LN gộp | Cả năm, đầu năm | 302 | 39,7 / 36,4 / +6% | **39,1 / 37,4 / +11%** |
| LN gộp | Năm kế tiếp | 904 | 61,9 / 57,7 / +3% | **44,7 / 43,9 / +2%** |
| LNTT | Quý tới | 1.430 | 65,5 / 69,1 / −30% | **62,2 / 67,5 / −24%** |
| LNTT | Cả năm, đầu năm | 302 | 45,3 / 59,3 / −20% | **38,4 / 47,6 / −20%** |
| LNTT | Năm kế tiếp | 904 | 88,1 / 83,1 / −49% | **49,4 / 65,3 / −22%** |
| LNST mẹ | Quý tới | 1.430 | 73,4 / 71,9 / −33% | **70,0 / 72,1 / −25%** |
| LNST mẹ | Cả năm, đầu năm | 302 | 56,0 / 63,9 / −18% | **44,8 / 57,1 / −18%** |
| LNST mẹ | Cả năm, sau Q2 | 302 | 52,1 / 43,4 / −27% | **42,1 / 38,4 / −28%** |
| LNST mẹ | Năm kế tiếp | 904 | 116,6 / 85,7 / −49% | **77,2 / 67,2 / −16%** |

Theo nhóm (WAPE LNST mẹ cả năm đầu năm / năm kế tiếp): phát triển dự án (65 mã) 59,4% / 128,9% → 47,3% / 84,2%;
KCN / cho thuê (18 mã) 33,3% / 34,7% → 28,2% / 30,7%. Tỷ lệ lần chạy có nhãn công bố 72,9% → 88,0%.

## 6. Hạn chế đã biết

- **DN điển hình**: sai số trung vị doanh thu quý tới cao hơn L1 phi tài chính (40,5% → 47,2%; nhóm phát triển dự án
  45,6% → 54,0%), cái giá của thành phần mức. WAPE và thiên lệch tốt hơn.
- **Lãi thanh lý công ty con / dự án** (VHM, VIC) ghi vào DT tài chính và lợi nhuận khác không dự phóng được từ BCTC:
  LNTT, LNST còn dự phóng thấp (−16% đến −28% tổng). Cần L2. Đã thử DT tài chính bình quân 8 quý không làm sạch, lợi
  nhuận khác theo mức: không cải thiện LNTT.
- **Sau Q2** doanh thu cả năm thiên thấp (−11%).
- Độ chính xác tuyệt đối thấp với nhóm phát triển dự án (LNST mẹ năm kế tiếp WAPE 84%): nên hiển thị cờ và độ tin cậy cạnh số.
- Tín hiệu chọn sau khi xem toàn mẫu (walk-forward chỉ loại nhìn trước ở hệ số). Mẫu nhỏ, bị DN lớn chi phối trong WAPE.
- Dữ liệu GBQ là bản cập nhật cuối, không point-in-time. Hệ số nên fit lại hằng năm (sau BCTC năm kiểm toán), qua quy trình
  đổi mô hình (owner duyệt, tăng phiên bản, cập nhật vân tay).

## 7. Lịch sử quyết định

| Ngày | Quyết định |
|---|---|
| 2026-12-01 | Owner: BĐS là family con `real_estate` kế thừa phi tài chính (dùng lại dòng, mã, engine cân vay), template L1 riêng; làm trước bảo hiểm. Nghiên cứu doanh thu, biên gộp, DT tài chính (`docs/nghien_cuu_bds_L1.md` mục 1–7) |
| 2026-12-02 | Owner: KCN / cho thuê tạm dùng L1 phi tài chính; mọi mã còn lại của ngành (kể cả VHM, VIC, CEO) là DN phát triển dự án. Dữ liệu thuyết minh đã xuất là tối đa (không có lịch sử lãi tiền gửi / thanh lý từ 2016). Bản thử v0.1: doanh thu log trên tín hiệu BS, biên gộp theo trọng số doanh thu |
| 2026-12-02 | Owner yêu cầu doanh thu bắt thay đổi mặt bằng (VHM); thử yếu tố mức / YoY / QoQ: không cải thiện; nguyên nhân là fit log dự phóng trung vị. Owner chọn **½ log + ½ mức** (v0.2) |
| 2026-12-02 | Phân rã LNTT: lãi vay năm kế tiếp bùng nổ ở PTL do lãi suất quý lấy quan sát 2017Q4. Thêm `max_age_quarters = 4` (v0.3); owner duyệt đưa cùng sửa vào L1 phi tài chính v2.7.2 |
| 2026-12-02 | Owner: KCN / cho thuê dùng chung L1 BĐS (tốt hơn L1 phi tài chính theo WAPE ở mọi kỳ, 12/18 mã doanh thu, 13/18 mã LNST). Fit lại thành phần mức trên đủ 79 mã (kết quả như fit không có KCN, chênh ≤ 1 điểm %). **Chốt L1 BĐS v1.0** trong thư viện v2.7.2 |
| 2026-12-03 | Owner: **L1 BĐS v1.2** (thư viện v2.7.5): kế thừa `quarterly_engine.handoff` của L1 phi tài chính v2.7.5 — năm t+2 trở đi xuất phát từ mức cả năm của năm quý cuối (giữ nguyên năm đầu, hội tụ về default năm trong 4 năm). Trước đó tổng LNST BĐS dự phóng +32% năm 2027 rồi −31,5% năm 2028 do giả định nhảy về default năm (biên gộp, số ngày, lãi suất) |
| 2026-12-03 | Owner: **L1 BĐS v1.3** (thư viện v2.7.6): VHM về lại L1 BĐS; VIC dự phóng = Σ công ty con niêm yết + phần còn lại (holding v1.0, docs/thiet_ke_cong_ty_me.md). Căn cứ: L1 phi tài chính kéo dài tăng trưởng đột biến 2025–2026 của VHM (doanh thu 2029 ≈ 1.190 nghìn tỷ, LNST mẹ ≈ 396 nghìn tỷ từ quý gốc 2026Q3); backtest walk-forward VHM quý gốc 2021Q4–2025Q4: LNST mẹ năm kế tiếp WAPE 32,7% (phi tài chính) so với 24,3% (L1 BĐS), năm hiện hành 33,7% so với 26,9% (`demo_test/backtest/exp/lumpy.py`). L1 BĐS dự phóng thấp năm 2026 khi có bán buôn (không đoán được từ BCTC): mọi cách thử đều thấp |
| 2026-12-02 | Owner: **L1 BĐS v1.1** (thư viện v2.7.3): VHM, VIC dùng L1 phi tài chính (khai báo `ticker_family` trong template real_estate, định tuyến ở `service.forecast`), theo nhận định của owner trên dự phóng năm sau bản v2.7.2. Lưu ý căn cứ: backtest walk-forward (`research/real_estate/out/errors.parquet`, L1 phi tài chính v2.7.1 so với L1 BĐS) phần lớn kỳ lại nghiêng về L1 BĐS cho hai mã này, vd. VHM LNST mẹ năm kế tiếp WAPE 31,4% (phi tài chính) so với 25,3%, VIC LNTT năm kế tiếp 102,2% so với 77,2%; riêng VIC LNST mẹ năm kế tiếp 161,9% so với 170,6% nghiêng về phi tài chính. Theo dõi lại khi có quý mới |

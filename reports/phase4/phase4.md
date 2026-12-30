# گزارش جامع فاز چهارم: تفسیرپذیری، زیرگروه‌ها و اولویت‌بندی تصمیم
**پروژه درس تحلیل داده — پاییز ۱۴۰۵ | مسیر ب: Amazon Reviews'23**

## ۱. تفسیر جهانی و محلی (تسک ۴.۱ — نوت‌بوک ۱۸)
تحلیل خطاهای بزرگ و وزن‌های جنبه‌ها نشان می‌دهد بخش عمده خطاهای مدل مربوط به کالیبراسیون شدت و امتیازهای میانی است.
| error_category | count | share_of_large_errors | mean_abs_error | mean_signed_error |
| --- | --- | --- | --- | --- |
| 4_Intensity_and_MidStar_Calibration | 2632 | 57.72 | 2.3836 | -0.2713 |
| 3_Mixed_Sentiment_Contrast | 1203 | 26.38 | 2.3584 | -0.6365 |
| 1_Ultra_Short_Ambiguous (<=4 words) | 451 | 9.89 | 2.5943 | 0.3917 |
| 2_Rating_Text_Mismatch_or_Sarcasm | 274 | 6.01 | 2.9471 | -1.4959 |

## ۲. موتور اولویت‌بندی بهبود برای فروشنده (تسک ۴.۲ — نوت‌بوک ۱۹)
تجمیع نقدها در واحد `(parent_asin, window)` با ضریب اطمینان حجم نمونه، اولویت‌های `Top-K` را استخراج می‌کند.
| aspect | unit_count | avg_priority_score | avg_neg_rate | share_of_units |
| --- | --- | --- | --- | --- |
| aspect_gift_kids_engagement | 1946 | 0.0443 | 0.2023 | 0.4871 |
| aspect_drone_flight_camera | 1180 | 0.0286 | 0.1798 | 0.2954 |
| aspect_battery_charging | 327 | 0.0311 | 0.1603 | 0.0819 |
| aspect_value_price_shipping | 272 | 0.02 | 0.1575 | 0.0681 |
| aspect_rc_car_performance | 270 | 0.0279 | 0.1656 | 0.0676 |

## ۳. ممیزی زیرگروه‌ها و انصاف (تسک ۴.۳ — نوت‌بوک ۲۰)
مقایسه `Seen` در برابر `Cold-Start`، رانش زمانی و پایداری زیرگروه‌ها.
| audit_scope | model | n_samples | macro_MAE | MAE | RMSE | R2 | Precision_neg | Recall_neg | F1_neg | ROC_AUC_neg | PR_AUC_neg | MAE_1star | MAE_2star | MAE_3star | MAE_4star | MAE_5star | subgroup | n_val_reviews | Tuned_Text_macroMAE | Tuned_Multimodal_macroMAE | delta_macroMAE | Tuned_Multimodal_F1_neg | test_year | n_reviews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cold_start_test | B5_tfidf_ridge_ref [All] | 156837.0 | 0.7305 | 0.5811 | 0.8554 | 0.6965 | 0.8735 | 0.6304 | 0.7323 | 0.9605 | 0.868 | 1.0941 | 0.848 | 0.712 | 0.6063 | 0.3919 |  |  |  |  |  |  |  |  |
| cold_start_test | B5_tfidf_ridge_ref [Seen] | 64800.0 | 0.7311 | 0.6007 | 0.8774 | 0.7003 | 0.8803 | 0.6415 | 0.7422 | 0.9595 | 0.8783 | 1.076 | 0.8424 | 0.7073 | 0.6252 | 0.4048 |  |  |  |  |  |  |  |  |
| cold_start_test | B5_tfidf_ridge_ref [Cold-Start] | 92037.0 | 0.731 | 0.5673 | 0.8397 | 0.6924 | 0.8677 | 0.621 | 0.7239 | 0.961 | 0.8591 | 1.1096 | 0.8524 | 0.7152 | 0.5943 | 0.3833 |  |  |  |  |  |  |  |  |
| cold_start_test | U4_tuned_text_aspects_only [All] | 156837.0 | 0.6915 | 0.6783 | 0.9081 | 0.658 | 0.8439 | 0.7257 | 0.7804 | 0.9625 | 0.8719 | 0.9278 | 0.6652 | 0.6217 | 0.6162 | 0.6265 |  |  |  |  |  |  |  |  |
| cold_start_test | U4_tuned_text_aspects_only [Seen] | 64800.0 | 0.6963 | 0.697 | 0.9268 | 0.6656 | 0.8511 | 0.7362 | 0.7895 | 0.9614 | 0.8815 | 0.9089 | 0.6618 | 0.6199 | 0.6403 | 0.6504 |  |  |  |  |  |  |  |  |
| cold_start_test | U4_tuned_text_aspects_only [Cold-Start] | 92037.0 | 0.6892 | 0.6651 | 0.8947 | 0.6508 | 0.8378 | 0.7168 | 0.7726 | 0.9631 | 0.8636 | 0.9439 | 0.6679 | 0.6228 | 0.6009 | 0.6105 |  |  |  |  |  |  |  |  |
| cold_start_test | M_final_tuned_multimodal [All] | 156837.0 | 0.7025 | 0.6832 | 0.9124 | 0.6548 | 0.8497 | 0.6983 | 0.7666 | 0.9614 | 0.8696 | 0.9853 | 0.6962 | 0.6106 | 0.6009 | 0.6195 |  |  |  |  |  |  |  |  |
| cold_start_test | M_final_tuned_multimodal [Seen] | 64800.0 | 0.6955 | 0.6917 | 0.9255 | 0.6665 | 0.8483 | 0.7424 | 0.7918 | 0.9614 | 0.8823 | 0.8957 | 0.6633 | 0.627 | 0.6482 | 0.6433 |  |  |  |  |  |  |  |  |
| cold_start_test | M_final_tuned_multimodal [Cold-Start] | 92037.0 | 0.7117 | 0.6772 | 0.9031 | 0.6442 | 0.851 | 0.661 | 0.7441 | 0.9612 | 0.8585 | 1.0622 | 0.7226 | 0.5995 | 0.5709 | 0.6034 |  |  |  |  |  |  |  |  |
| subgroup_val |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | Remote & App Controlled Vehicles | 53707.0 | 0.652 | 0.6443 | -0.0077 | 0.8168 |  |  |
| subgroup_val |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | Remote & App Controlled Vehicle Parts | 38241.0 | 0.7221 | 0.7354 | 0.0133 | 0.7177 |  |  |
| subgroup_val |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | Quadcopters & Multirotors | 32582.0 | 0.6786 | 0.6749 | -0.0037 | 0.7978 |  |  |
| subgroup_val |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | Power Plant & Driveline Systems | 5128.0 | 0.7035 | 0.7239 | 0.0204 | 0.7231 |  |  |
| subgroup_val |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | Vehicle Bodies & Scale Accessories | 4633.0 | 0.724 | 0.7465 | 0.0225 | 0.6889 |  |  |
| subgroup_val |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | Robots | 3939.0 | 0.657 | 0.6405 | -0.0166 | 0.8418 |  |  |
| temporal_test | B5_tfidf_ridge_ref | 119638.0 | 0.7316 | 0.5847 | 0.8599 | 0.6976 | 0.8748 | 0.6305 | 0.7329 | 0.9605 | 0.8702 | 1.095 | 0.8488 | 0.7133 | 0.6077 | 0.3931 |  |  |  |  |  |  | 2022.0 | 119638.0 |
| temporal_test | U4_tuned_text_aspects_only | 119638.0 | 0.6929 | 0.6816 | 0.9119 | 0.6599 | 0.8457 | 0.7248 | 0.7806 | 0.9624 | 0.8738 | 0.9285 | 0.6672 | 0.6237 | 0.6159 | 0.6293 |  |  |  |  |  |  | 2022.0 | 119638.0 |
| temporal_test | M_final_tuned_multimodal | 119638.0 | 0.7035 | 0.6868 | 0.9165 | 0.6565 | 0.8508 | 0.7 | 0.7681 | 0.9613 | 0.872 | 0.982 | 0.6987 | 0.6106 | 0.6032 | 0.623 |  |  |  |  |  |  | 2022.0 | 119638.0 |
| temporal_test | B5_tfidf_ridge_ref | 37199.0 | 0.727 | 0.5696 | 0.8408 | 0.6925 | 0.8692 | 0.6299 | 0.7304 | 0.9602 | 0.8602 | 1.0909 | 0.8454 | 0.708 | 0.6024 | 0.3883 |  |  |  |  |  |  | 2023.0 | 37199.0 |
| temporal_test | U4_tuned_text_aspects_only | 37199.0 | 0.6867 | 0.6676 | 0.8956 | 0.6511 | 0.8379 | 0.7289 | 0.7796 | 0.9628 | 0.8655 | 0.9252 | 0.6584 | 0.6154 | 0.6171 | 0.6177 |  |  |  |  |  |  | 2023.0 | 37199.0 |
| temporal_test | M_final_tuned_multimodal | 37199.0 | 0.6997 | 0.6719 | 0.8992 | 0.6484 | 0.8456 | 0.6923 | 0.7613 | 0.9617 | 0.8609 | 0.9972 | 0.6879 | 0.6106 | 0.5942 | 0.6083 |  |  |  |  |  |  | 2023.0 | 37199.0 |

## ۴. تحلیل حساسیت، هزینه خطا و تمایز همبستگی از علیت (تسک ۴.۴ — نوت‌بوک ۲۱)
- **تحلیل حساسیت:** تغییر آستانه `min_reviews` به `10, 20, 50` جایگاه اول را حفظ می‌کند و روی جنبه‌های ثانویه اثر می‌گذارد.
- **هزینه خطاها:** از دست رفتن شکایت واقعی (`False Negative`) هزینه نارضایتی و مرجوعی دارد؛ هشدار کاذب (`False Positive`) هزینه بررسی تیم محصول را بالا می‌برد.
- **همبستگی در برابر علیت:** رتبه‌بندی مبتنی بر شواهد مشاهده‌ای است و بدون آزمایش مداخله‌ای (A/B Test) ادعای علّی ندارد.
| min_reviews | aspect | unit_count | avg_priority_score | avg_neg_rate | share_of_units |
| --- | --- | --- | --- | --- | --- |
| 10 | aspect_gift_kids_engagement | 3503 | 0.0405 | 0.209 | 0.39 |
| 10 | aspect_drone_flight_camera | 2300 | 0.0249 | 0.1956 | 0.2561 |
| 10 | aspect_battery_charging | 1277 | 0.0301 | 0.1844 | 0.1422 |
| 10 | aspect_value_price_shipping | 1112 | 0.0188 | 0.1685 | 0.1238 |
| 10 | aspect_rc_car_performance | 790 | 0.0243 | 0.1852 | 0.088 |
| 20 | aspect_gift_kids_engagement | 1946 | 0.0443 | 0.2023 | 0.4871 |
| 20 | aspect_drone_flight_camera | 1180 | 0.0286 | 0.1798 | 0.2954 |
| 20 | aspect_battery_charging | 327 | 0.0311 | 0.1603 | 0.0819 |
| 20 | aspect_value_price_shipping | 272 | 0.02 | 0.1575 | 0.0681 |
| 20 | aspect_rc_car_performance | 270 | 0.0279 | 0.1656 | 0.0676 |
| 50 | aspect_gift_kids_engagement | 691 | 0.048 | 0.1815 | 0.5283 |
| 50 | aspect_drone_flight_camera | 454 | 0.0312 | 0.1442 | 0.3471 |
| 50 | aspect_rc_car_performance | 84 | 0.0334 | 0.1414 | 0.0642 |
| 50 | aspect_battery_charging | 47 | 0.0346 | 0.1741 | 0.0359 |
| 50 | aspect_value_price_shipping | 32 | 0.0171 | 0.1623 | 0.0245 |

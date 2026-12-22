# W-EWMA (Block) trên PS, FT60, FT300 (CHB-MIT, 5 kiến trúc, seed 7/11/23)

Kiểm tra thăm dò ngày 21/12/2026. Dùng nguyên tham số của CP, không chỉnh lại. `v1_channel_conv` là DTDGC-Lite. Khoảng tin cậy và p theo 23 người, chưa hiệu chỉnh nhiều phép so sánh. FT180 chưa chạy. Chạy từ gốc repo: `python results/08_causal_norm_ps_ft/run_check.py PS out.json`, rồi `analyse.py out.json`.

## PS

```text
1FA/h raw dtdgc sens 41.8 (42/41/42) FA 1.10 F1 20.4 macro 60.2 lat 22 zero 4.0
1FA/h raw v1_channel_conv sens 42.1 (48/32/47) FA 0.99 F1 21.3 macro 61.9 lat 17 zero 3.0
1FA/h raw eegnet sens 57.9 (55/59/60) FA 1.01 F1 27.4 macro 73.4 lat 17 zero 2.0
1FA/h raw deepconvnet sens 65.5 (66/79/52) FA 1.06 F1 29.3 macro 76.5 lat 16 zero 1.0
1FA/h raw tcn sens 48.9 (56/45/45) FA 0.99 F1 24.2 macro 66.4 lat 17 zero 3.0
1FA/h ewma dtdgc sens 60.5 (58/63/61) FA 0.96 F1 25.8 macro 80.9 lat 14 zero 1.0
1FA/h ewma v1_channel_conv sens 65.1 (71/61/63) FA 0.94 F1 28.6 macro 79.0 lat 14 zero 0.0
1FA/h ewma eegnet sens 73.9 (74/72/76) FA 0.87 F1 32.9 macro 83.2 lat 12 zero 1.0
1FA/h ewma deepconvnet sens 83.1 (82/84/83) FA 0.88 F1 36.3 macro 89.8 lat 10 zero 0.0
1FA/h ewma tcn sens 61.9 (58/64/63) FA 0.85 F1 29.2 macro 80.0 lat 16 zero 1.0
1FA/h ewma-raw dtdgc +20.7 [+9.0,+32.4] p=0.0043 13/1
1FA/h ewma-raw v1_channel_conv +17.1 [+4.6,+29.3] p=0.0195 14/5
1FA/h ewma-raw eegnet +9.8 [+3.4,+16.9] p=0.0068 10/1
1FA/h ewma-raw deepconvnet +13.2 [+5.9,+21.2] p=0.0024 12/1
1FA/h ewma-raw tcn +13.6 [+5.1,+23.2] p=0.0171 11/2
1FA/h raw Lite - dtdgc +1.6 [-4.2,+8.1] p=0.8311 7/4
1FA/h raw Lite - eegnet -11.6 [-18.2,-5.2] p=0.0027 1/12
1FA/h raw Lite - deepconvnet -14.6 [-24.5,-5.9] p=0.0029 1/11
1FA/h raw Lite - tcn -4.5 [-15.4,+5.4] p=0.4360 4/8
1FA/h ewma Lite - dtdgc -2.0 [-8.8,+4.5] p=0.6698 6/8
1FA/h ewma Lite - eegnet -4.3 [-11.6,+2.6] p=0.1979 5/9
1FA/h ewma Lite - deepconvnet -10.8 [-19.0,-3.7] p=0.0103 2/10
1FA/h ewma Lite - tcn -1.1 [-8.8,+6.3] p=0.9321 8/7
2FA/h raw dtdgc sens 54.4 (53/53/56) FA 2.10 F1 16.4 macro 70.8 lat 14 zero 2.0
2FA/h raw v1_channel_conv sens 60.7 (67/54/61) FA 2.04 F1 18.5 macro 76.7 lat 13 zero 2.0
2FA/h raw eegnet sens 79.3 (77/80/81) FA 1.98 F1 23.3 macro 85.4 lat 13 zero 1.0
2FA/h raw deepconvnet sens 84.5 (82/90/81) FA 2.14 F1 23.1 macro 88.9 lat 11 zero 0.0
2FA/h raw tcn sens 59.4 (64/56/58) FA 2.14 F1 17.7 macro 75.1 lat 15 zero 2.0
2FA/h ewma dtdgc sens 71.8 (67/71/77) FA 1.80 F1 20.1 macro 86.4 lat 13 zero 1.0
2FA/h ewma v1_channel_conv sens 74.9 (80/77/68) FA 1.87 F1 21.0 macro 86.0 lat 13 zero 0.0
2FA/h ewma eegnet sens 81.6 (84/78/83) FA 1.77 F1 22.8 macro 88.8 lat 11 zero 0.0
2FA/h ewma deepconvnet sens 90.8 (94/87/91) FA 1.76 F1 24.9 macro 94.3 lat 9 zero 0.0
2FA/h ewma tcn sens 76.8 (79/72/79) FA 1.72 F1 22.3 macro 88.5 lat 12 zero 0.0
2FA/h ewma-raw dtdgc +15.6 [+6.7,+25.3] p=0.0024 11/1
2FA/h ewma-raw v1_channel_conv +9.4 [-0.4,+19.8] p=0.0803 10/3
2FA/h ewma-raw eegnet +3.4 [-0.4,+8.5] p=0.1562 4/2
2FA/h ewma-raw deepconvnet +5.4 [+1.3,+10.2] p=0.0391 7/2
2FA/h ewma-raw tcn +13.4 [+6.0,+21.9] p=0.0015 11/1
2FA/h raw Lite - dtdgc +5.9 [-0.7,+14.6] p=0.2188 5/2
2FA/h raw Lite - eegnet -8.7 [-15.2,-3.3] p=0.0078 0/8
2FA/h raw Lite - deepconvnet -12.2 [-24.2,-2.1] p=0.0391 1/8
2FA/h raw Lite - tcn +1.6 [-4.6,+7.6] p=0.5566 6/4
2FA/h ewma Lite - dtdgc -0.4 [-5.6,+5.2] p=0.9102 3/6
2FA/h ewma Lite - eegnet -2.7 [-7.5,+1.2] p=0.5332 5/6
2FA/h ewma Lite - deepconvnet -8.3 [-14.8,-3.0] p=0.0020 0/10
2FA/h ewma Lite - tcn -2.5 [-7.6,+2.1] p=0.5566 5/5
```

## FT60

```text
1FA/h raw dtdgc sens 43.1 (32/57/40) FA 1.30 F1 19.6 macro 64.9 lat 26 zero 3.0
1FA/h raw v1_channel_conv sens 45.2 (48/50/38) FA 1.01 F1 23.1 macro 59.4 lat 23 zero 2.0
1FA/h raw eegnet sens 40.6 (38/40/44) FA 1.16 F1 19.6 macro 61.9 lat 28 zero 3.0
1FA/h raw deepconvnet sens 28.9 (28/34/24) FA 2.07 F1 8.4 macro 51.3 lat 26 zero 4.0
1FA/h raw tcn sens 47.5 (43/47/53) FA 1.16 F1 22.4 macro 68.1 lat 24 zero 3.0
1FA/h ewma dtdgc sens 60.2 (51/61/68) FA 1.18 F1 23.4 macro 77.4 lat 15 zero 2.0
1FA/h ewma v1_channel_conv sens 60.3 (55/62/64) FA 0.89 F1 27.6 macro 72.7 lat 24 zero 1.0
1FA/h ewma eegnet sens 56.9 (55/52/63) FA 0.97 F1 25.8 macro 77.3 lat 18 zero 2.0
1FA/h ewma deepconvnet sens 66.7 (68/67/65) FA 1.02 F1 28.0 macro 80.1 lat 16 zero 1.0
1FA/h ewma tcn sens 57.5 (59/55/59) FA 0.98 F1 25.3 macro 77.3 lat 19 zero 3.0
1FA/h ewma-raw dtdgc +12.5 [+7.2,+18.6] p=0.0001 14/0
1FA/h ewma-raw v1_channel_conv +13.3 [+1.6,+23.1] p=0.0094 17/3
1FA/h ewma-raw eegnet +15.4 [+6.3,+25.6] p=0.0049 11/1
1FA/h ewma-raw deepconvnet +28.8 [+16.9,+41.5] p=0.0006 15/1
1FA/h ewma-raw tcn +9.2 [+4.6,+14.2] p=0.0010 11/1
1FA/h raw Lite - dtdgc -5.4 [-13.0,+1.9] p=0.1625 7/10
1FA/h raw Lite - eegnet -2.5 [-11.6,+7.0] p=0.4722 7/11
1FA/h raw Lite - deepconvnet +8.1 [-1.5,+18.3] p=0.1626 10/6
1FA/h raw Lite - tcn -8.7 [-14.6,-2.9] p=0.0129 6/11
1FA/h ewma Lite - dtdgc -4.7 [-13.2,+1.9] p=0.5186 5/7
1FA/h ewma Lite - eegnet -4.7 [-13.4,+2.7] p=0.4131 3/8
1FA/h ewma Lite - deepconvnet -7.4 [-15.0,-1.8] p=0.0068 1/10
1FA/h ewma Lite - tcn -4.6 [-13.8,+2.9] p=0.6848 5/8
2FA/h raw dtdgc sens 55.7 (47/64/57) FA 2.66 F1 14.6 macro 74.6 lat 17 zero 2.0
2FA/h raw v1_channel_conv sens 59.6 (63/56/59) FA 1.85 F1 19.1 macro 74.4 lat 18 zero 2.0
2FA/h raw eegnet sens 52.7 (51/56/52) FA 2.26 F1 15.7 macro 72.7 lat 18 zero 0.0
2FA/h raw deepconvnet sens 46.2 (45/45/48) FA 2.20 F1 12.0 macro 68.5 lat 25 zero 4.0
2FA/h raw tcn sens 58.4 (57/60/59) FA 1.96 F1 17.9 macro 77.6 lat 15 zero 3.0
2FA/h ewma dtdgc sens 70.3 (61/72/78) FA 2.18 F1 17.5 macro 82.6 lat 16 zero 2.0
2FA/h ewma v1_channel_conv sens 69.9 (70/68/72) FA 1.82 F1 19.8 macro 78.5 lat 17 zero 1.0
2FA/h ewma eegnet sens 66.3 (63/64/72) FA 1.86 F1 18.7 macro 82.4 lat 10 zero 1.0
2FA/h ewma deepconvnet sens 76.2 (74/76/79) FA 1.96 F1 20.2 macro 84.8 lat 11 zero 0.0
2FA/h ewma tcn sens 64.0 (64/64/64) FA 1.74 F1 18.8 macro 81.4 lat 13 zero 0.0
2FA/h ewma-raw dtdgc +7.9 [+3.7,+12.4] p=0.0039 9/1
2FA/h ewma-raw v1_channel_conv +4.2 [-5.5,+12.1] p=0.1914 12/3
2FA/h ewma-raw eegnet +9.7 [+3.1,+16.8] p=0.0049 10/2
2FA/h ewma-raw deepconvnet +16.2 [+8.4,+24.9] p=0.0006 13/1
2FA/h ewma-raw tcn +3.9 [+0.5,+8.3] p=0.0645 8/2
2FA/h raw Lite - dtdgc -0.3 [-5.0,+4.1] p=0.9515 7/7
2FA/h raw Lite - eegnet +1.7 [-3.7,+7.9] p=0.7910 5/7
2FA/h raw Lite - deepconvnet +5.9 [-0.1,+12.9] p=0.1138 8/4
2FA/h raw Lite - tcn -3.2 [-7.6,+0.8] p=0.1902 4/9
2FA/h ewma Lite - dtdgc -4.0 [-12.4,+2.3] p=0.3750 4/6
2FA/h ewma Lite - eegnet -3.9 [-12.6,+3.0] p=0.4922 4/6
2FA/h ewma Lite - deepconvnet -6.2 [-13.0,-1.5] p=0.0098 2/8
2FA/h ewma Lite - tcn -2.9 [-11.5,+4.0] p=0.5195 4/7
```

## FT300

```text
1FA/h raw dtdgc sens 59.4 (55/56/67) FA 1.16 F1 26.9 macro 72.2 lat 14 zero 2.0
1FA/h raw v1_channel_conv sens 54.1 (65/44/53) FA 1.35 F1 23.9 macro 69.0 lat 19 zero 2.0
1FA/h raw eegnet sens 56.6 (58/50/62) FA 1.09 F1 26.3 macro 72.4 lat 13 zero 3.0
1FA/h raw deepconvnet sens 43.8 (47/44/41) FA 1.43 F1 14.8 macro 64.0 lat 17 zero 4.0
1FA/h raw tcn sens 60.8 (66/55/62) FA 1.06 F1 27.9 macro 75.9 lat 14 zero 3.0
1FA/h ewma dtdgc sens 69.5 (65/66/78) FA 0.86 F1 31.6 macro 83.0 lat 13 zero 1.0
1FA/h ewma v1_channel_conv sens 53.9 (47/53/62) FA 0.94 F1 24.6 macro 71.1 lat 16 zero 1.0
1FA/h ewma eegnet sens 61.4 (58/62/64) FA 0.88 F1 28.4 macro 79.8 lat 14 zero 1.0
1FA/h ewma deepconvnet sens 70.9 (74/72/67) FA 0.97 F1 30.4 macro 84.6 lat 12 zero 0.0
1FA/h ewma tcn sens 72.5 (72/73/73) FA 0.94 F1 31.7 macro 84.1 lat 13 zero 1.0
1FA/h ewma-raw dtdgc +10.8 [+3.4,+20.0] p=0.0098 8/2
1FA/h ewma-raw v1_channel_conv +2.0 [-13.7,+16.1] p=0.4328 11/7
1FA/h ewma-raw eegnet +7.4 [-0.2,+15.9] p=0.0781 7/1
1FA/h ewma-raw deepconvnet +20.6 [+9.6,+33.2] p=0.0015 11/1
1FA/h ewma-raw tcn +8.3 [+2.0,+15.8] p=0.0195 7/2
1FA/h raw Lite - dtdgc -3.2 [-7.1,+0.4] p=0.1475 4/7
1FA/h raw Lite - eegnet -3.4 [-9.6,+3.7] p=0.1523 3/7
1FA/h raw Lite - deepconvnet +5.0 [-1.0,+11.6] p=0.1602 7/3
1FA/h raw Lite - tcn -6.8 [-14.3,-1.6] p=0.0156 1/7
1FA/h ewma Lite - dtdgc -11.9 [-23.3,-3.4] p=0.0068 1/11
1FA/h ewma Lite - eegnet -8.7 [-20.3,+0.4] p=0.0549 2/11
1FA/h ewma Lite - deepconvnet -13.5 [-25.2,-3.5] p=0.0100 1/12
1FA/h ewma Lite - tcn -13.1 [-24.5,-4.1] p=0.0063 2/10
2FA/h raw dtdgc sens 68.5 (65/63/77) FA 2.67 F1 17.6 macro 78.5 lat 10 zero 2.0
2FA/h raw v1_channel_conv sens 66.5 (75/56/68) FA 2.32 F1 19.2 macro 76.8 lat 14 zero 1.0
2FA/h raw eegnet sens 70.3 (64/72/75) FA 2.07 F1 21.5 macro 81.2 lat 12 zero 2.0
2FA/h raw deepconvnet sens 57.6 (56/56/61) FA 2.00 F1 15.4 macro 77.6 lat 11 zero 1.0
2FA/h raw tcn sens 71.7 (76/69/70) FA 2.09 F1 21.5 macro 80.7 lat 14 zero 3.0
2FA/h ewma dtdgc sens 76.8 (69/77/84) FA 1.84 F1 21.3 macro 86.5 lat 11 zero 0.0
2FA/h ewma v1_channel_conv sens 69.9 (72/67/72) FA 1.75 F1 20.3 macro 79.9 lat 15 zero 0.0
2FA/h ewma eegnet sens 68.1 (68/67/70) FA 1.80 F1 19.7 macro 82.9 lat 8 zero 1.0
2FA/h ewma deepconvnet sens 82.2 (82/81/84) FA 1.85 F1 22.7 macro 89.3 lat 11 zero 0.0
2FA/h ewma tcn sens 76.0 (76/76/76) FA 1.47 F1 25.0 macro 86.3 lat 11 zero 0.0
2FA/h ewma-raw dtdgc +8.0 [+2.2,+15.0] p=0.0273 8/2
2FA/h ewma-raw v1_channel_conv +3.1 [-10.7,+16.5] p=0.6908 9/6
2FA/h ewma-raw eegnet +1.6 [-2.8,+6.3] p=0.5469 5/3
2FA/h ewma-raw deepconvnet +11.7 [+4.1,+20.8] p=0.0078 8/1
2FA/h ewma-raw tcn +5.6 [+0.2,+12.0] p=0.1641 6/3
2FA/h raw Lite - dtdgc -1.7 [-4.3,+0.8] p=0.2500 3/6
2FA/h raw Lite - eegnet -4.5 [-10.2,-0.1] p=0.1094 2/6
2FA/h raw Lite - deepconvnet -0.8 [-9.9,+7.9] p=1.0000 6/3
2FA/h raw Lite - tcn -3.9 [-9.6,+0.6] p=0.2188 3/4
2FA/h ewma Lite - dtdgc -6.6 [-16.3,+1.5] p=0.2207 2/8
2FA/h ewma Lite - eegnet -3.0 [-14.3,+8.5] p=0.5049 3/8
2FA/h ewma Lite - deepconvnet -9.4 [-19.9,+0.7] p=0.0400 1/10
2FA/h ewma Lite - tcn -6.4 [-16.2,+1.6] p=0.1191 3/8
```

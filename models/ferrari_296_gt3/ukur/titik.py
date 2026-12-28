"""Titik yang dibaca di foto asli (Wikimedia Commons): 'potongan px,py' pada tangkapan layar; dijadikan piksel foto selebar 2560. _L/_R = sisi mobil, tanpa akhiran = tengah."""
from foto import D
T = '''A0 b emF 868,772 hpl_R 418,664 hpl_L 958,585 hlI_R 335,740 hvO_R 428,575 hvO_L 815,522 mirO_L 596,215 wsB_L 530,345
A0 d hlB_R 235,403 npO_R 742,528 npI_L 978,477 fogTI_R 388,530 fogBI_R 370,683 fogTO_R 212,520
A0 a hubF_R 797,773 fuel_R 430,142 latF_R 1045,535 hlO_R 1012,608 siTI_R 383,197 siTO_R 290,235 siBO_R 305,345 hdl_R 366,375 mirO_R 384,290 wsB_R 795,383 wsT_R 738,98
A0 c cU1_R 990,395 cU2_R 1228,505
B0 a emF 279,532 hpl_L 588,466 hpl_R 230,425 hlO_L 993,447 hlI_L 640,512 hlB_L 700,548 latF_L 980,392 cU1_L 992,558 cU2_L 824,622 fogTI_L 592,632 fogBI_L 615,726 fogTO_L 708,630 npO_R 150,590 npI_R 205,607 npI_L 285,617 npO_L 355,627 hvO_L 617,402 hvO_R 357,383 wsB_R 573,283
B0 b hubF_L 290,591 hubR_L 1022,447 mirO_L 656,265 dloF_L 380,310 siTI_L 778,215 siTO_L 842,243 siBO_L 815,330 hdl_L 740,348 wsT_L 430,113
B1 a exh_R 347,412 exh_L 155,383 emR 254,287 tlO_R 648,345 epRT_R 548,102 epFT_R 706,96 epFB_R 712,172 pR_R 490,283 pF_R 553,288 pR_L 198,247 pF_L 262,252 fuel_R 1168,183 latR_R 983,250 hol_R 1085,163 hubR_R 966,567 df_R 406,588 dfb_R 403,728 df_L 64,528 dfb_L 64,662
B1 b hubF_R 986,470 hdl_R 440,356 dloF_R 722,258
A2 a exh_R 515,822 exh_L 220,760 emR 358,642 tlI_R 715,695 tlO_R 990,740 epRT_R 897,403 epFT_R 1082,368 epFB_R 1098,480 pR_R 705,630 pF_R 778,628 pR_L 260,562 pF_L 337,562 ecl_R 912,528 ecl_L 545,483
A2 c df_R 632,640 dfb_R 632,830 df_L 107,490 dfb_L 118,660
A2 b fuel_R 520,412 latR_R 463,547 hol_R 445,405 hubF_R 1120,618 hdl_R 830,590
A2 d hubR_R 458,513
O1 c emF 400,457 hpl_R 285,243 hpl_L 820,342 hlI_L 912,412 npO_R 210,510 npI_R 297,557 npI_L 425,578 npO_L 540,607 fogTI_L 855,590
O1 d hlB_L 365,476 hlO_L 693,263 fogBI_L 240,718 hubF_L 850,365 cU1_L 735,437 cU2_L 525,545
O1 b latF_L 657,663 mirO_L 1135,380 siTI_L 1035,240 siTO_L 1113,262 siBO_L 1110,352 wsB_L 795,470 wsT_L 797,190
O1 a mirO_R 530,290 hvO_R 425,650 hvO_L 800,710
O2 c exh_R 797,306 exh_L 485,197 df_R 925,628 dfb_R 932,848 df_L 385,375 dfb_L 408,553
O2 a emR 626,510 pR_R 1040,517 pF_R 1135,505 pR_L 560,397 pF_L 663,397 tlI_R 1035,612 ecl_L 890,308
O2 b epRT_R 15,295 epFT_R 297,203 fuel_R 640,255 hol_R 555,235 latR_R 592,427 hubF_R 1190,455 dloF_R 1040,265 hdl_R 955,435 mirO_R 1265,245 tlO_R 148,690
O2 d hubR_R 555,453
V0 d emF 639,407 hpl_R 179,285 hpl_L 860,219 npO_R 457,555 npI_R 588,540 npI_L 752,522 npO_L 868,483
V0 c hlI_R 990,355 hlB_R 862,412 hlO_R 527,210 fogTI_R 1035,545 fogBI_R 1018,705 cU1_R 470,400 cU2_R 698,500
V0 a latF_R 578,618 mirO_R 98,360 siTI_R 283,258 siTO_R 172,293 wsB_R 500,465 wsT_R 535,160
V0 b mirO_L 812,290 wsB_L 660,410 wsT_L 375,135
R0 a emR 848,445 exh_L 640,583 exh_R 1062,578 ecl_L 645,220 ecl_R 1062,215 pR_L 543,370 pR_R 1158,362 tlO_L 207,415 tlI_L 425,435 df_L 495,783
R0 b tlI_R 762,425 tlO_R 985,395 df_R 710,770
F0 a emF 868,485 hpl_R 618,417 hpl_L 1030,405 hlI_R 552,447 hlO_R 310,380 hlB_R 475,475 latF_R 333,338 npO_R 762,558 npI_R 835,558 npI_L 928,552 npO_L 1000,548 fogTI_R 560,545 fogBI_R 556,627 siTI_R 182,180 siTO_R 108,188 siBO_R 115,270
V1 a emR 497,329 exh_L 362,422 exh_R 630,433 pR_L 340,297 pR_R 738,315 tlO_L 103,330 tlI_L 250,330 tlI_R 768,352 tlO_R 947,365 df_L 243,563 df_R 722,588 dfb_L 243,690 dfb_R 716,712 hubR_R 1113,543
S2 a fuel_R 740,365 hubR_R 427,630 latR_R 432,431 hdl_R 940,545 epRT_R 10,320 epFT_R 162,320 pF_R 275,373 pR_R 212,370
S2 b hubF_R 740,677 latF_R 913,528 hlO_R 928,570 dloF_R 515,480 hpl_R 1107,508
S0 a hubR_R 568,545 fuel_R 877,268 latR_R 585,302 hdl_R 1122,422 hol_R 802,248 exh_R 158,404
S0 b hubF_R 827,560 dloF_R 520,365 latF_R 990,405 hlO_R 1015,440
T0 a fuel_R 1050,537 hol_R 1020,565 ecl_L 525,825 ecl_R 872,800 latR_R 1178,742 latR_L 229,805'''
A = {}
for l in T.splitlines():
    q = l.split(); h, s, L = D[q[0]]; f, x, y = L['abcd'.index(q[1])]
    for n, u in zip(q[2::2], q[3::2]): a, b = map(float, u.split(',')); A.setdefault(q[0], {})[n] = (x+a/s, y+b/s)

"""Titik yang dibaca di tiap foto putar resmi (P1..P8, 2400x1600). Ditulis dalam koordinat potongan layar, diubah ke piksel P di sini."""
S=1/.9
UB={'1':(560,192,S),'5':(512,112,S),'7a':(48,184,1),'7b':(1248,184,1),'3a':(16,184,1),'3b':(1216,184,1),'8a':(304,192,S),'8b':(1104,192,S),'2a':(448,176,S),'2b':(1040,176,S),'4a':(160,112,S),'4b':(800,112,S),'6a':(384,112,S),'6b':(1024,112,S)}
def P(t,u,v):x,y,s=UB[t];return x+u*s,y+v*s
T='''7a hubF_L 449,698 pA_L 727,646 pAt_L 735,262 h1a_L 1083,373 h1b_L 1205,369 hoc_L 316,348 hor_L 620,273 smFa_L 326,465  raF_L 985,90
7b hubR_L 586,702 pBb_L 42,637 pBt_L 43,285 pC_L 513,248 pC2_L 521,444 h2a_L 373,340 h2b_L 497,331 ttip_L 869,267 ttop_L 1018,191 smRa_L 786,524 smRb_L 912,458 qin_L 813,143 qout_L 866,133 spo_L 993,70 raR_L 832,50
3a hubR_R 551,703 pBb_R 1096,637 pBt_R 1093,287 pC_R 624,248 pC2_R 617,444 h1b_R 1131,369 h2a_R 763,340 h2b_R 640,331 ttip_R 268,267 ttop_R 122,192 smRa_R 351,526 smRb_R 227,458 qin_R 326,141 qout_R 271,132 spo_R 145,72 raR_R 303,50
3b hubF_R 687,697 pA_R 406,645 pAt_R 403,262 h1a_R 53,373 hoc_R 818,348 hor_R 513,273  smFa_R 811,467 raF_R 153,90
8a hubF_L 862,654 pA_L 980,587 hoc_L 785,312 hor_L 901,237 hin_L 527,383 emF 290,342 pfT_R 192,430 pfT_L 355,432 pfB_L 355,502 pfB_R 195,497 sen_L 601,457 smFt_L 800,357 smFa_L 822,421 raF_L 988,79
8b hubR_L 653,581 pBb_L 466,557 pBt_L 459,255 pC_L 610,231 h1a_L 419,333 h1b_L 470,325 h2a_L 588,302 h2b_L 631,297 ttip_L 713,259 ttop_L 731,207 qin_L 672,157
2a hubF_R 681,666 hubR_R 172,604 pA_R 557,601 pBb_R 351,570 pBt_R 356,268 pC_R 207,246 h1a_R 398,347 h1b_R 347,342 h2a_R 230,318 h2b_R 187,313 ttip_R 103,269 ttop_R 91,222 hoc_R 755,326 hor_R 638,250 hin_R 1008,397 sen_R 937,472 smFt_R 736,373 smFa_R 714,441 qin_R 147,178 raF_R 552,93
2b emF 712,355 pfT_R 651,446 pfT_L 812,444 pfB_L 809,512 pfB_R 651,515
1 emF 574,343 pfT_R 473,441 pfT_L 678,441 pfB_L 678,513 pfB_R 473,513 sen_R 238,464 sen_L 910,460 hin_R 317,387 hin_L 832,384
5 emR 609,277 prT_L 509,362 prT_R 714,362 prB_R 714,431 prB_L 509,431 tin_L 307,200 tin_R 910,195 tlo_L 284,476 tlo_R 938,471 gb_L 286,548 gb_R 938,544 sr1_L 282,597 sr2_L 495,597 sr2_R 727,595 sr1_R 940,590
4a hubR_R 957,711 ttip_R 776,284 tin_R 608,199 tlo_R 602,474 gb_R 603,549 gb_L 107,547 prT_L 263,368 prT_R 420,364 prB_R 412,434 prB_L 256,434 emR 341,285 sr1_R 588,595 sr2_R 407,594 sr2_L 229,590 sr1_L 82,587 smRb_R 809,483 smRa_R 882,545
4b hubF_R 892,645 pA_R 806,605 pBb_R 609,629 pBt_R 601,318 pC_R 387,277 pC2_R 437,461 h1a_R 686,396 h1b_R 636,397 h2a_R 481,364 h2b_R 421,354 qin_R 191,157
6a hubR_L 629,716 hubF_L 120,645 pA_L 206,606 pBb_L 402,628 pBt_L 409,318 pC_L 625,272 pC2_L 573,461 h1a_L 324,397 h1b_L 374,389 h2a_L 529,362 h2b_L 590,350 ttip_L 810,281 smRb_L 781,482 smRa_L 706,545 qin_L 819,157
6b tin_L 404,199 tlo_L 410,473 gb_L 408,549 gb_R 906,541 emR 674,284 prT_L 589,364 prT_R 749,367 prB_R 756,432 prB_L 598,430 sr1_L 420,592 sr2_L 601,591 sr2_R 782,589 sr1_R 929,583'''
A={}
for l in T.splitlines():
    t,*q=l.split()
    for n,p in zip(q[::2],q[1::2]):A.setdefault('P'+t[0],{})[n]=P(t,*map(float,p.split(',')))

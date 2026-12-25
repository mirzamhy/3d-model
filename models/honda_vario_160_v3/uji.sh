#!/bin/bash
# uji.sh <bagian> <pandang|-> <cocok|-> : render pandangan dan kecocokan bersamaan
cd "$(dirname "$0")"; [ "$2" != "-" ] && bash coba.sh --bagian $1 --pandang $2 --sampel 14 --res ${4:-900x620} & [ "$3" != "-" ] && bash "$(dirname "$0")/coba.sh" --bagian $1 --cocok $3 --sampel 8 & wait

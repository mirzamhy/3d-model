#!/bin/bash
# akhir.sh -> render akhir, satu tampilan per proses, dengan cek berkas
cd "$(dirname "$0")"; export T=400
r() { n=$1; shift; rm -f renders/$n.png; ./b.sh --pandang $n --sampel 40 --res 1400x875 "$@" >/dev/null; [ -s renders/$n.png ] && echo "OK $n" || echo "GAGAL $n"; }
for n in hero_kiri belakang34 hero_kanan samping_kiri kabin_depan setir_dekat konsol_dekat jok_depan baris_belakang; do r $n; done
r pintu_kiri --buka 'Door_FL:-62,Door_RL:-62'; r bagasi_buka --buka 'Tailgate:-78'

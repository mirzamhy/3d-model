"""Daftar objek kota dan sumber foto acuannya di Wikimedia Commons.

Format: id -> (judul, [sumber, ...]). Sumber "k:" = nama kategori, selain itu = kata pencarian.
Angka di belakang "*" = jumlah maksimum gambar dari sumber itu (bawaan 4).
"""

DAFTAR = {
    # ------------------------------------------------------------------ gedung
    "menara_kaca": ("Menara kantor kaca", ["Menara BCA Jakarta*3", "Sudirman Jakarta skyscrapers street view*4", "glass office tower facade*5", "skyscraper glass curtain wall*5", "office tower entrance lobby exterior glass*3", "skyscraper Jakarta office tower glass*4", "k:Gama Tower*2", "k:Wisma 46*3", "Sudirman Central Business District tower*3", "skyscraper curtain wall facade detail*3", "helipad rooftop skyscraper aerial*2"]),
    "menara_setback": ("Menara bertingkat (setback)", ["setback skyscraper stepped tower*4", "art deco skyscraper setbacks*4", "postmodern office tower crown*3", "k:Menara BCA*2", "k:The Energy (Jakarta)*2", "stepped tower building top crown*2"]),
    "gedung_kantor": ("Gedung kantor menengah", ["office building Surabaya*4", "mid-rise office building facade*4", "gedung kantor Jakarta*4", "office building ribbon windows*3", "gedung perkantoran*3"]),
    "apartemen": ("Apartemen tinggi", ["apartment tower Jakarta*4", "apartemen Surabaya*3", "k:Apartment buildings in Jakarta*4", "residential tower balconies facade*4", "apartemen tower balcony air conditioner*2"]),
    "rusun": ("Rumah susun", ["rumah susun*6", "public housing flats walk-up block*4", "HDB flat block low rise*3", "rumah susun Jakarta*5", "rusunawa*5", "k:Rumah susun*4", "walk-up apartment block Indonesia*3"]),
    "hotel": ("Hotel", ["hotel building Surabaya*4", "hotel Yogyakarta building exterior*4", "hotel entrance porte cochere*3", "hotel building Bandung*4"]),
    "mal": ("Mal / pusat belanja", ["mal Jakarta*4", "shopping centre exterior Indonesia*4", "Tunjungan Plaza*3", "shopping mall building exterior Southeast Asia*4", "shopping mall Jakarta exterior*4", "mall Surabaya building*4", "plaza mall facade Indonesia*4", "shopping mall entrance atrium exterior*3"]),
    "ruko": ("Ruko", ["ruko*5", "shophouses Indonesia*4", "pertokoan ruko jalan*3", "shophouse row modern three storey*3", "k:Shophouses in Indonesia*4"]),
    "gedung_parkir": ("Gedung parkir", ["multi-storey car park exterior*5", "parking garage building ramp*4", "parking structure facade*4", "gedung parkir*2"]),
    "masjid": ("Masjid", ["masjid raya kubah menara*5", "mosque Indonesia dome minaret*4", "masjid agung*3", "k:Mosques in Surabaya*3", "masjid kampung*2"]),
    "gereja": ("Gereja", ["gereja Indonesia church building*5", "gereja Surabaya*3", "gereja Jakarta*4", "church Indonesia facade tower*3"]),
    "sekolah": ("Sekolah", ["sekolah dasar negeri gedung*5", "school building Indonesia*4", "SMA Negeri gedung sekolah*4", "classroom corridor school Indonesia*2"]),
    "rumah_sakit": ("Rumah sakit", ["rumah sakit umum daerah gedung*5", "hospital Indonesia building*4", "RSUD*4", "hospital building entrance canopy Indonesia*2"]),
    "minimarket": ("Minimarket", ["Indomaret*5", "Alfamart*5", "k:Convenience stores in Indonesia*3", "minimarket Indonesia*2"]),
    "spbu": ("SPBU", ["SPBU Pertamina*6", "Pertamina gas station*4", "petrol station Indonesia*3", "filling station canopy dispenser*2"]),
    "gedung_kolonial": ("Gedung kolonial", ["Kota Tua Jakarta colonial building*4", "Lawang Sewu*3", "Dutch colonial architecture Surabaya building*3", "gedung kolonial Belanda*4", "Museum Fatahillah facade*2"]),
    "pasar": ("Pasar tradisional", ["pasar tradisional gedung*5", "traditional market building Indonesia*4", "k:Markets in Surabaya*3", "pasar Yogyakarta*3"]),
    "stasiun": ("Stasiun kereta", ["stasiun KRL Jakarta platform*5", "Commuterline station Jakarta building*4", "stasiun kereta api peron*4", "railway station platform canopy Indonesia*3"]),
    "gudang": ("Gudang", ["warehouse building exterior*4", "gudang pelabuhan*4", "port warehouse shed*4", "industrial warehouse metal roof loading dock*4"]),
    "balai_desa": ("Balai desa / pendopo", ["balai desa*6", "kantor kepala desa*3", "pendopo*5", "kantor desa Indonesia*2"]),
    "pos_ronda": ("Pos ronda", ["pos ronda*7", "pos kamling*5", "poskamling*4", "k:Pos ronda*4", "gardu ronda*3"]),
    # ------------------------------------------------------------------ rumah
    "rumah_minimalis": ("Rumah minimalis 2 lantai", ["two storey modern house exterior*5", "modern residential house facade carport*4", "rumah minimalis*5", "modern house Indonesia two storey*4", "minimalist house facade two storey*4", "house Surabaya residential*3", "perumahan cluster rumah*2"]),
    "rumah_tipe36": ("Rumah tipe 36", ["perumahan rumah sederhana Indonesia*4", "rumah subsidi perumahan*4", "small house housing estate Indonesia*4", "single-storey house tile roof Indonesia*4"]),
    "rumah_kampung": ("Rumah kampung atap genteng", ["rumah kampung Jawa*5", "rumah limasan*4", "Javanese village house*4", "rumah desa genteng*3", "kampung house Java*2"]),
    "rumah_joglo": ("Rumah joglo", ["rumah joglo*6", "k:Joglo*6", "joglo house Java*4", "joglo roof structure soko guru*2"]),
    "rumah_panggung": ("Rumah panggung", ["rumah panggung*6", "stilt house Indonesia*4", "stilt houses fishing village*4", "rumah panggung Bugis*3"]),
    # ------------------------------------------------------------------ jalan
    "jalan_kota": ("Jalan kota", ["Jalan Sudirman Jakarta road*4", "jalan raya Surabaya*4", "boulevard median road Indonesia*4", "road markings asphalt lane Indonesia*3"]),
    "persimpangan": ("Persimpangan dan zebra cross", ["intersection Jakarta*4", "simpang empat*4", "zebra cross Indonesia*4", "pedestrian crossing Jakarta*3", "persimpangan jalan*3"]),
    "bundaran": ("Bundaran", ["Bundaran HI*6", "roundabout Indonesia*4", "bundaran*4", "roundabout aerial*2"]),
    "trotoar": ("Trotoar dan ubin pemandu", ["trotoar Jakarta*5", "trotoar*4", "tactile paving Indonesia*4", "sidewalk Jakarta pedestrian*3", "curb ramp tactile paving*2"]),
    "jalan_desa": ("Jalan desa dan gang", ["jalan desa*5", "gang kampung Jakarta alley*4", "village road Java*4", "jalan kampung paving*3"]),
    "jembatan": ("Jembatan dan jalan layang", ["jalan layang Jakarta flyover*4", "flyover Surabaya*3", "concrete girder bridge road pier*4", "jembatan jalan raya*4", "overpass pier underside*1"]),
    "jpo": ("Jembatan penyeberangan orang", ["pedestrian overpass*5", "pedestrian footbridge stairs road Asia*5", "skybridge Jakarta Transjakarta bridge*4", "footbridge over highway*4", "jembatan penyeberangan orang*5", "pedestrian bridge Jakarta*5", "JPO Jakarta*4", "footbridge over road Indonesia*3"]),
    "rel_perlintasan": ("Rel dan perlintasan", ["perlintasan kereta api*5", "level crossing Indonesia*5", "railway track ballast sleepers Indonesia*3", "palang pintu kereta*3"]),
    # ------------------------------------------------------------------ kendaraan pribadi
    "mobil_city": ("Mobil kota (hatchback)", ["Honda Brio front*4", "Honda Brio rear*3", "Honda Brio side*2", "Toyota Agya*3", "Daihatsu Ayla*2", "Honda Brio interior*1"]),
    "mobil_mpv": ("Mobil MPV", ["Toyota Avanza front*3", "Toyota Avanza rear*3", "Toyota Avanza side*3", "2022 Toyota Avanza*3", "Daihatsu Xenia*2", "Toyota Avanza interior*1", "Toyota Avanza Veloz*2"]),
    "mobil_sedan": ("Mobil sedan / taksi", ["Toyota Vios front*3", "Toyota Vios rear*3", "Toyota Vios sedan side*2", "taxi Jakarta Blue Bird*4", "Toyota Vios interior*1", "Toyota Limo taxi*2"]),
    "mobil_suv": ("Mobil SUV", ["Toyota Fortuner front*4", "Toyota Fortuner rear*3", "Toyota Fortuner side*3", "Mitsubishi Pajero Sport 2016*4", "Toyota Fortuner interior*1"]),
    "mobil_pikap": ("Pikap", ["Suzuki Carry pickup*5", "Suzuki Mega Carry*4", "Mitsubishi L300 pickup*4", "Daihatsu Gran Max pick up*3", "pickup truck Indonesia*2"]),
    "truk_boks": ("Truk boks", ["Mitsubishi Fuso Canter box truck*4", "Isuzu Elf box truck*4", "Mitsubishi Colt Diesel*4", "Hino Dutro*4", "box truck side view*2"]),
    "truk_kontainer": ("Truk trailer kontainer", ["container truck Indonesia*4", "semi-trailer container truck side*4", "Hino tractor container trailer*4", "container trailer chassis*3", "Tanjung Priok truck*2"]),
    "ambulans": ("Ambulans", ["ambulans Indonesia*6", "ambulance Indonesia*5", "Toyota HiAce ambulance*4", "Suzuki APV ambulance*3"]),
    "motor_bebek": ("Motor bebek", ["Honda Supra X 125*5", "Honda Revo motorcycle*3", "Yamaha Jupiter*3", "Honda Wave 125*4", "underbone motorcycle side*2"]),
    "motor_matik": ("Motor matik", ["Honda Vario 125*5", "Honda BeAT*4", "Yamaha Mio*4", "Honda Scoopy*3", "Honda Vario*2"]),
    "motor_sport": ("Motor sport", ["Yamaha V-Ixion*4", "Honda CB150R*5", "Suzuki GSX-S150*3", "Honda CB150R StreetFire*3", "Yamaha Vixion*3"]),
    "sepeda": ("Sepeda", ["sepeda onthel*5", "city bicycle side view*4", "utility bicycle*3", "Dutch bicycle roadster*3", "bicycle drivetrain chain crank*1"]),
    # ------------------------------------------------------------------ transportasi umum
    "angkot": ("Angkot", ["angkot*7", "angkot Bogor*4", "angkutan kota Suzuki Carry*3", "k:Angkot*4", "mikrolet*3", "angkot interior*1"]),
    "bus_kota": ("Bus kota", ["Transjakarta bus*5", "Transjakarta Scania*3", "Transjakarta Mercedes-Benz*3", "Suroboyo Bus*3", "Transjakarta bus interior*1", "Transjakarta electric bus*2"]),
    "bus_gandeng": ("Bus gandeng", ["Transjakarta articulated bus*6", "articulated bus side*4", "Transjakarta Zhongtong*3", "articulated bus joint bellows*3", "bus gandeng*3"]),
    "bajaj": ("Bajaj", ["bajaj Jakarta*7", "k:Bajaj (vehicle) in Indonesia*4", "auto rickshaw Jakarta*4", "Bajaj RE auto rickshaw*3", "bajaj BBG*3"]),
    "becak": ("Becak", ["becak*6", "becak Yogyakarta*5", "k:Becak*4", "cycle rickshaw Indonesia*3"]),
    "krl": ("Kereta komuter (KRL)", ["KRL Commuterline*5", "KRL Jabodetabek 205*4", "KRL Tokyo Metro 6000 Jakarta*3", "KAI Commuter train*3", "electric multiple unit bogie*2", "KRL Commuterline interior*1"]),
    "mrt": ("MRT layang", ["MRT Jakarta train*6", "MRT Jakarta Ratangga*4", "LRT Jakarta train*3", "LRT Jabodebek*3", "elevated railway viaduct pier Jakarta MRT*3"]),
    # ------------------------------------------------------------------ kapal dan pelabuhan
    "kapal_kontainer": ("Kapal kontainer", ["Meratus container ship*4", "container ship feeder side*4", "container ship bow bulbous*3", "container ship stern*3", "Tanjung Perak container ship*3", "container ship superstructure bridge*2"]),
    "kapal_feri": ("Kapal feri ro-ro", ["KMP ferry Merak Bakauheni*5", "KMP ferry Indonesia*5", "Ketapang Gilimanuk ferry*4", "ro-ro ferry bow ramp*3"]),
    "kapal_tunda": ("Kapal tunda", ["tugboat Indonesia*4", "tugboat side view*5", "harbour tug fenders*4", "kapal tunda*3", "tugboat propeller dry dock*1"]),
    "perahu_nelayan": ("Perahu nelayan", ["traditional fishing boats Java beach*5", "perahu Madura*4", "perahu nelayan*6", "fishing boat Indonesia Muncar*4", "fishing boats Java colorful*4", "jukung outrigger*3"]),
    "pinisi": ("Kapal pinisi", ["pinisi*7", "pinisi ship sails*4", "phinisi*4", "Sunda Kelapa pinisi*4"]),
    "derek_sts": ("Derek dermaga (STS)", ["ship-to-shore crane*5", "container crane quay*4", "Tanjung Priok container crane*3", "quay crane boom trolley spreader*3", "gantry crane container port*3"]),
    "derek_rtg": ("Derek lapangan (RTG)", ["rubber tyred gantry crane*6", "RTG crane container yard*5", "transtainer container yard crane*3", "yard gantry crane containers*3"]),
    "kontainer": ("Kontainer", ["intermodal container 20 foot*4", "shipping container 40 foot side*4", "shipping container doors*4", "container corner casting*3", "container stack port*2"]),
    "reach_stacker": ("Reach stacker", ["reach stacker*8", "reachstacker container*6", "Kalmar reach stacker*3"]),
    "forklift": ("Forklift", ["forklift truck*6", "forklift side view*4", "counterbalance forklift*4", "forklift mast*2"]),
    "mercusuar": ("Mercusuar", ["mercusuar*7", "lighthouse Indonesia*5", "k:Lighthouses in Indonesia*4", "lighthouse lantern room Fresnel*2"]),
    "dermaga": ("Dermaga", ["dermaga pelabuhan*5", "quay wall fender bollard*5", "mooring bollard quay*4", "pier piles port Indonesia*3"]),
    # ------------------------------------------------------------------ perabot jalan
    "lampu_lalin": ("Lampu lalu lintas", ["traffic light pole intersection Indonesia*4", "traffic signal mast arm*4", "pedestrian traffic light signal*4", "traffic light Indonesia*5", "traffic light Jakarta*3", "lampu lalu lintas*5", "traffic signal head countdown*3"]),
    "lampu_jalan": ("Lampu jalan", ["street light Jakarta*4", "lampu jalan*4", "street lamp LED pole*4", "Malioboro street lamp*3", "double arm street light median*2"]),
    "halte": ("Halte bus", ["halte Transjakarta*5", "bus stop Indonesia*4", "halte bus*4", "bus shelter side*3"]),
    "rambu": ("Rambu lalu lintas", ["road sign Indonesia*6", "rambu lalu lintas*5", "traffic sign Indonesia*4", "directional road sign gantry Indonesia*3"]),
    "bangku": ("Bangku taman", ["park bench side*5", "bangku taman*4", "cast iron park bench*4", "park bench Indonesia*3"]),
    "tempat_sampah": ("Tempat sampah", ["tempat sampah*6", "trash bin Indonesia*5", "public litter bin street*4"]),
    "tiang_listrik": ("Tiang listrik", ["utility pole transformer*5", "concrete electric pole street*4", "power pole insulators crossarm*4", "tiang listrik*6", "utility pole Indonesia*5", "electric pole transformer Indonesia*4", "utility pole transformer crossarm insulator*2"]),
    "papan_iklan": ("Papan iklan / videotron", ["billboard Jakarta*4", "videotron*4", "billboard Indonesia*4", "large billboard steel monopole*4"]),
    "hidran": ("Hidran dan bollard", ["fire hydrant Indonesia*4", "fire hydrant pillar*4", "street bollard sphere concrete*4", "bollard sidewalk*3"]),
    "gerobak": ("Gerobak kaki lima", ["gerobak*6", "street food cart Indonesia*5", "gerobak bakso*4", "pedagang kaki lima*4"]),
    "warung": ("Warung", ["warung*7", "warung kopi*4", "warung makan*4", "warung tenda*3"]),
    "gapura": ("Gapura kampung", ["gapura*6", "gapura kampung*4", "gapura desa*4", "village gate Java*3"]),
    # ------------------------------------------------------------------ alam dan desa
    "pohon_peneduh": ("Pohon peneduh", ["Samanea saman tree*6", "trembesi*4", "Pterocarpus indicus street tree*3", "shade tree Indonesia street*3", "tree branching trunk crown rain tree*2"]),
    "kelapa": ("Pohon kelapa", ["Cocos nucifera tree*6", "coconut palm trees Indonesia*4", "coconut palm crown fronds*4", "coconut tree trunk*2"]),
    "palem_raja": ("Palem raja", ["Roystonea regia*7", "royal palm avenue*5", "Roystonea crownshaft*3"]),
    "pisang": ("Pohon pisang", ["banana plant*6", "pohon pisang*5", "Musa banana plantation Indonesia*4"]),
    "bambu": ("Rumpun bambu", ["bamboo clump*6", "rumpun bambu*4", "bamboo culm leaves Indonesia*4", "bambu petung*2"]),
    "sawah": ("Sawah", ["sawah terasering*6", "rice terrace Bali*4", "rice field Java*5", "paddy field seedlings rows*3"]),
    "gubuk": ("Gubuk sawah", ["gubuk sawah*7", "hut rice field Indonesia*5", "gubuk*4", "saung sawah*3"]),
    "lumbung": ("Lumbung padi", ["lumbung padi*6", "lumbung Lombok*5", "leuit*4", "rice barn Indonesia*4"]),
    "traktor_tangan": ("Traktor tangan", ["traktor tangan*5", "two-wheel tractor rice field*5", "hand tractor paddy*5", "walking tractor*3"]),
    "kerbau": ("Kerbau dan sapi", ["kerbau*5", "water buffalo Indonesia*5", "water buffalo side view*4", "kerbau membajak sawah*3"]),
    "jembatan_bambu": ("Jembatan bambu", ["jembatan bambu*7", "bamboo bridge Indonesia*6", "bamboo bridge*4"]),
    "sumur": ("Sumur timba", ["sumur*5", "water well Indonesia*4", "sumur timba*4", "dug well pulley bucket*4"]),
    "orang_sawah": ("Orang-orangan sawah dan pagar", ["scarecrow rice field*5", "orang-orangan sawah*5", "bamboo fence Indonesia*4", "pagar bambu*3"]),
    "pejalan": ("Pejalan kaki", ["pedestrians Jakarta*5", "people walking Indonesia street*5", "petani sawah*3", "walking person side view gait*3"]),
}


# Sumber kategori tambahan: kategori tidak terkena galat "cirrussearch-too-busy" dan lebih tepat sasaran.
_TAMBAH = {
    "ambulans": ["k:Toyota HiAce ambulances*5", "k:Ambulances in Indonesia*5"], "apartemen": ["k:Apartment buildings in Jakarta*5", "k:Residential skyscrapers in Jakarta*5", "k:Apartments in Indonesia*5"],
    "bundaran": ["k:Roundabouts in Indonesia*5", "k:Bundaran HI*5", "k:Aerial photographs of roundabouts*6", "k:Roundabouts in the Netherlands*4"],
    "derek_rtg": ["k:Rubber tyred gantry cranes*7"], "derek_sts": ["k:Container cranes*6", "k:Container cranes in Rotterdam*4", "k:Ship-to-shore cranes*5"],
    "dermaga": ["k:Quays*4", "k:Container terminals*4", "k:Port of Tanjung Perak*5", "k:Bollards on quays*3"], "gedung_kantor": ["k:Office buildings in Jakarta*6", "k:Office buildings in Indonesia*6", "k:Office buildings in Surabaya*5"],
    "gedung_parkir": ["k:Multi-storey car parks*5"], "gereja": ["k:Churches in Jakarta*4", "k:Churches in Surabaya*5", "k:Churches in Yogyakarta*4"], "gudang": ["k:Warehouses in Indonesia*4", "k:Warehouses in Germany*4", "k:Logistics centres*5", "k:Warehouses*5"],
    "halte": ["k:Bus stops in Indonesia*5", "k:Bus shelters*4"], "hotel": ["k:Hotels in Surabaya*5", "k:Hotels in Yogyakarta*5", "k:Hotels in Jakarta*5"], "jalan_desa": ["k:Roads in Indonesia*4", "k:Rural roads in Indonesia*5", "k:Unpaved roads in Indonesia*4", "k:Village roads*5"],
    "jalan_kota": ["k:Streets in Surabaya*5", "k:Streets in Jakarta*4", "k:Jalan Sudirman, Jakarta*4"], "jembatan": ["k:Road bridges in Indonesia*6", "k:Bridges in Surabaya*5", "k:Girder bridges*4", "k:Bridges in Java*4"],
    "kapal_feri": ["k:Ro-ro ferries*4", "k:Ferries of Indonesia*6"], "kapal_tunda": ["k:Tugboats*5", "k:Tugboats of Indonesia*4"], "kerbau": ["k:Water buffalo in Indonesia*6", "k:Bubalus bubalis*4", "k:Water buffaloes*4"],
    "kontainer": ["k:Intermodal containers*5"], "lampu_jalan": ["k:Street lights*4", "k:LED street lights*5", "k:Street lights in Indonesia*5"], "lampu_lalin": ["k:Traffic lights in Indonesia*5", "k:Traffic lights*4"],
    "mal": ["k:Shopping malls in Jakarta*6", "k:Shopping malls in Surabaya*6", "k:Shopping malls in Indonesia*5"], "masjid": ["k:Mosques in East Java*6", "k:Mosques in Jakarta*5", "k:Mosques in Yogyakarta*4"],
    "menara_kaca": ["k:Skyscrapers in Jakarta*7", "k:Glass curtain walls*4"], "menara_setback": ["k:Art Deco skyscrapers*5", "k:Empire State Building*3", "k:Setbacks (architecture)*4", "k:Art Deco skyscrapers in New York City*5"],
    "mercusuar": ["k:Lighthouses in Indonesia*6"], "minimarket": ["k:Indomaret*5", "k:Alfamart*5"], "mobil_pikap": ["k:Suzuki Carry pickup*4", "k:Suzuki Carry (2019)*6", "k:Suzuki Carry Futura*4"], "mobil_sedan": ["k:Toyota Vios (XP150)*5"], "mobil_suv": ["k:Toyota Fortuner (AN160)*6"],
    "papan_iklan": ["k:Billboards in Indonesia*6", "k:Billboards*5"], "pasar": ["k:Markets in Indonesia*5", "k:Markets in Yogyakarta*5", "k:Markets in Central Java*5", "k:Pasar Gede Harjonagoro*4", "k:Markets in Jakarta*4"],
    "pejalan": ["k:Pedestrians in Indonesia*6", "k:People of Indonesia*3", "k:Pedestrians*4"], "perahu_nelayan": ["k:Fishing boats in Indonesia*6", "k:Jukung*5", "k:Fishing vessels of Indonesia*4"],
    "persimpangan": ["k:Road intersections in Indonesia*6", "k:Road junctions in Jakarta*4", "k:Road intersections*4", "k:Aerial photographs of road intersections*4"], "pinisi": ["k:Pinisi*8"], "pos_ronda": ["k:Pos ronda*6"],
    "rel_perlintasan": ["k:Level crossings in Indonesia*7"], "ruko": ["k:Shophouses in Indonesia*5", "k:Shophouses in Singapore*3", "k:Shophouses in Malaysia*4", "k:Commercial buildings in Indonesia*4"], "rumah_joglo": ["k:Joglo*7"], "rumah_kampung": ["k:Houses in Java*5", "k:Kampung Naga*4", "k:Traditional houses in Java*4"],
    "rumah_minimalis": ["k:Houses in Jakarta*5", "k:Houses in Surabaya*5", "k:Modern houses*5", "k:Houses in Indonesia*5", "k:Contemporary houses*4"], "rumah_panggung": ["k:Rumah panggung*6", "k:Stilt houses in Indonesia*7"],
    "rumah_sakit": ["k:Hospitals in Surabaya*5", "k:Hospitals in Jakarta*6", "k:Hospitals in Indonesia*5"], "rumah_tipe36": ["k:Housing estates in Indonesia*6", "k:Housing in Indonesia*5", "k:Houses in Indonesia*4", "k:Row houses in Indonesia*4"], "rusun": ["k:Rumah susun*4"], "sekolah": ["k:Elementary schools in Indonesia*5"],
    "stasiun": ["k:Surabaya Gubeng Station*5", "k:Railway stations in East Java*4", "k:Manggarai Station*4", "k:Railway platforms in Indonesia*4"], "traktor_tangan": ["k:Two-wheel tractors*8", "k:Two-wheel tractors in Indonesia*5"], "truk_kontainer": ["k:Semi-trailer trucks in Indonesia*5", "k:Hino 700*4", "k:Container trucks*5"],
    "sawah": ["k:Rice paddies in Java*5", "k:Rice paddies in Indonesia*5"], "gubuk": ["k:Huts in Indonesia*6", "k:Field huts*4"], "lumbung": ["k:Rice barns in Indonesia*7", "k:Lumbung*5"], "sumur": ["k:Water wells in Indonesia*6", "k:Water wells with pulleys*4", "k:Water wells*4"],
    "kelapa": ["k:Cocos nucifera*6"], "bambu": ["k:Bamboo in Indonesia*5", "k:Bamboo groves*4", "k:Bambusoideae*4"], "pisang": ["k:Musa (plants)*4", "k:Banana plants*6", "k:Banana plantations in Indonesia*4"], "palem_raja": ["k:Roystonea regia*6"], "pohon_peneduh": ["k:Samanea saman*6", "k:Street trees in Indonesia*5"],
    "jembatan_bambu": ["k:Bamboo bridges*7", "k:Bamboo bridges in Indonesia*5"], "orang_sawah": ["k:Scarecrows*6", "k:Scarecrows in Indonesia*5"], "hidran": ["k:Fire hydrants in Indonesia*5", "k:Fire hydrants*6"], "gerobak": ["k:Food carts in Indonesia*7", "k:Pedagang kaki lima*5"], "warung": ["k:Warungs*7", "k:Warung*6"], "gapura": ["k:Gapura*7", "k:Gates in Indonesia*5"],
}
for _id, _s in _TAMBAH.items():
    if _id in DAFTAR:
        DAFTAR[_id] = (DAFTAR[_id][0], [*_s, *[x for x in DAFTAR[_id][1] if not x.startswith("k:")]])
    else:
        print("id tidak dikenal:", _id)

# Putaran kedua: kategori yang sudah dipastikan ada isinya (24 Des 2026), didahulukan.
_PASTI = {
    "dermaga": ["k:Mooring bollards*6", "k:Port of Tanjung Priok*7", "k:Piers in Indonesia*5"], "jembatan": ["k:Bridges in Jakarta*7", "k:Suramadu Bridge*5", "k:Bridges in Indonesia*6"],
    "kelapa": ["k:Coconut trees in Indonesia*9"], "pisang": ["k:Banana trees*8", "k:Musa × paradisiaca*4"], "palem_raja": ["k:Roystonea regia*9"], "sumur": ["k:Water wells*9"],
    "orang_sawah": ["k:Scarecrows*7", "k:Scarecrows in Indonesia*5"], "gubuk": ["k:Saung*6", "k:Huts in Indonesia*6"], "warung": ["k:Warung*8", "k:Food stalls in Indonesia*5"],
    "gedung_kantor": ["k:Office buildings in Indonesia*9", "k:Office buildings in Jakarta*6"], "pasar": ["k:Markets in Indonesia*8", "k:Markets in Jakarta*7"], "truk_kontainer": ["k:Semi-trailer trucks*7", "k:Trucks in Indonesia*8"],
    "lampu_jalan": ["k:Street lights in Indonesia*9", "k:Street lights*4"], "papan_iklan": ["k:Billboards in Indonesia*9", "k:Billboards*7"], "gudang": ["k:Warehouses in Indonesia*8", "k:Warehouses*8"],
    "rumah_minimalis": ["k:Houses in Indonesia*9", "k:Housing in Indonesia*7"], "rumah_tipe36": ["k:Housing in Indonesia*10", "k:Houses in Java*6"], "rumah_kampung": ["k:Houses in Java*8"], "rumah_joglo": ["k:Joglo*9"],
    "jalan_kota": ["k:Streets in Jakarta*9", "k:Streets in Yogyakarta*5"], "menara_setback": ["k:Skyscrapers in Surabaya*3", "k:Art Deco skyscrapers*9"], "rumah_sakit": ["k:Hospitals in Indonesia*10"], "mal": ["k:Shopping malls in Jakarta*9"], "masjid": ["k:Mosques in East Java*9"],
}
for _id, _s in _PASTI.items():
    DAFTAR[_id] = (DAFTAR[_id][0], [*_s, *[x for x in DAFTAR[_id][1] if x not in _s]])

# Putaran ketiga: subkategori untuk lima objek yang sesudah dikurasi masih di bawah 10 foto.
_TIGA = {
    "rumah_tipe36": ["k:Public Housing in Indonesia*9", "k:Residential buildings in Indonesia*6", "k:Bungalows in Indonesia*5"],
    "rumah_minimalis": ["k:Villas in Indonesia*9", "k:Bungalows in Indonesia*5", "k:Modernist houses*6"],
    "rumah_sakit": ["k:Hospitals in Surabaya*9", "k:Siloam Hospitals*6", "k:Mitra Keluarga*5"],
    "pasar": ["k:Market halls in Indonesia*7", "k:Markets in Java*9", "k:Market stalls in Indonesia*6"],
    "truk_kontainer": ["k:Twelve-wheeled truck rigs*12", "k:Container trucks*6", "k:Semi-trailer trucks in Indonesia*5"],
}
for _id, _s in _TIGA.items():
    DAFTAR[_id] = (DAFTAR[_id][0], [*_s, *[x for x in DAFTAR[_id][1] if x not in _s]])

# Putaran keempat: foto perumahan yang judulnya sudah dicek satu per satu.
_EMPAT = {
    "rumah_tipe36": ["intitle:\"Perumahan City Land Sumber\"*5", "intitle:\"Perumahan City Land Cirebon\"*5", "intitle:perumahan*12", "k:Houses in Bogor*5"],
    "rumah_minimalis": ["k:Houses in Bandung*8", "k:Houses in East Java*6", "k:Minimalist architecture*3"],
}
for _id, _s in _EMPAT.items():
    DAFTAR[_id] = (DAFTAR[_id][0], [*_s, *[x for x in DAFTAR[_id][1] if x not in _s]])
DAFTAR["rumah_tipe36"] = (DAFTAR["rumah_tipe36"][0], ["intitle:\"rumah sederhana\"*12", "rumah subsidi*3", *DAFTAR["rumah_tipe36"][1]])

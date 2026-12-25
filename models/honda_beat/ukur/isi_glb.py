import json, struct, sys
b=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); bv=j['bufferViews']
print('node',len(j['nodes']),'mesh',len(j['meshes']),'bahan',len(j['materials']),'gambar',[(i.get('name'),round(bv[i['bufferView']]['byteLength']/1e6,2)) for i in j['images']])
A=j['accessors']; print('segitiga',sum(A[p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives']))
for m in j['materials']:
    if m['name'] in('Meter','Ikon','Kunci_Muka','Clear_Lens','Kaca_Meter','LED_DRL','Lencana'): print(m['name'],{k:v for k,v in m.items() if k!='name'})
for i in j['nodes']:
    if i['name'] in('Steer_Assembly','Wheel_F','Wheel_R'): print(i['name'],'anak',len(i.get('children',[])))

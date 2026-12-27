import hashlib,base64,json,struct,urllib.request,pathlib
root=pathlib.Path(__file__).resolve().parent.parent
out=root/'app/src/main/assets'
models={}
for spec in json.loads((root/'reference-assets.json').read_text()):
    result=urllib.request.urlopen(spec['url'],timeout=120).read()
    assert hashlib.sha256(result).hexdigest()==spec['sha256'], spec['id']+' hash mismatch'
    if spec['clips']<0:
        assert result.startswith(b'\x89PNG\r\n\x1a\n')
        (out/(spec['id']+'.png')).write_bytes(result)
    else:
        assert result[:4]==b'glTF'
        length,typ=struct.unpack_from('<II',result,12)
        assert typ==0x4e4f534a
        gltf=json.loads(result[20:20+length])
        assert len(gltf['meshes'])>0 and len(gltf.get('animations',[]))==spec['clips']
        assert all('uri' not in image for image in gltf.get('images',[]))
        models[spec['id']]=base64.b64encode(result).decode('ascii')
        print(spec['id'],len(gltf['meshes']),'meshes',spec['clips'],'clips')
(out/'model-data.js').write_text('window.FRONTIER_ASSETS='+json.dumps(models,separators=(',',':'))+';')
print('All pinned actual model assets and references verified')

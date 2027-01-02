"""The painted sky (art/world/sky_hd.py) and the ground under a Pokemon (art/world/stands) into Unreal, over the pixel ones of the same names:  python -X utf8 convert/sky_hd.py
Undone by a whole run of unreal_import.py, which puts the old pictures back; so run this after it."""
import os, re, sys
try: import unreal as u
except ImportError: u = None
if u:
    ROOT = os.path.abspath(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).replace('\\', '/'); FROM = ROOT + '/art/world/sky'; TO = '/Game/Boundless/textures'; T = []
    for f in sorted(os.listdir(FROM)): t = u.AssetImportTask(); t.filename = f'{FROM}/{f}'; t.destination_path = TO; t.destination_name = 'T_' + f[:-4]; t.automated = t.replace_existing = True; t.save = False; T.append(t)
    for f in sorted(os.listdir(ROOT + '/art/world/stands')): t = u.AssetImportTask(); t.filename = f'{ROOT}/art/world/stands/{f}'; t.destination_path = '/Game/Boundless/mons'; t.destination_name = 'T_' + f[:-4]; t.automated = t.replace_existing = True; t.save = False; T.append(t)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(T); n = 0
    for t in T:
        x = u.load_asset(f'{t.destination_path}/{t.destination_name}')
        for k, v in dict(filter=u.TextureFilter.TF_DEFAULT, mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS, compression_settings=u.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=u.TextureGroup.TEXTUREGROUP_WORLD, srgb=True, never_stream=True, address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_CLAMP).items(): x.set_editor_property(k, v)
        n += u.EditorAssetLibrary.save_loaded_asset(x)
    for f in sorted(os.listdir(ROOT + '/art/world/stands')): # one the old pictures do not have gets its material here
        M = '/Game/Boundless/materials/MI_mon_'
        if not u.EditorAssetLibrary.does_asset_exist(M + f[:-4]):
            i = u.EditorAssetLibrary.duplicate_asset(M + 'stand_cave', M + f[:-4]); u.MaterialEditingLibrary.set_material_instance_texture_parameter_value(i, 'Tex', u.load_asset('/Game/Boundless/mons/T_' + f[:-4])); u.EditorAssetLibrary.save_loaded_asset(i)
    u.log(f'REMASTER sky: {n} of {len(T)} pictures')
else:
    import subprocess
    from pathlib import Path
    ROOT = Path(__file__).resolve().parent.parent; log = ROOT / 'Saved/Logs/sky_hd.log'; subprocess.run([os.environ['USERPROFILE'] + '/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe', str(ROOT / 'BoundlessRemaster.uproject'), '-run=pythonscript', f'-script={Path(__file__).resolve().as_posix()}', '-unattended', '-nosplash', '-AllowCommandletRendering', '-Multiprocess', f'-abslog={log}'], stdout=subprocess.DEVNULL)
    L = [l for l in log.read_text('utf8', 'replace').splitlines() if 'REMASTER sky' in l or 'LogPython: Error' in l]; print('\n'.join(L)); sys.exit(not any((m := re.search(r'REMASTER sky: (\d+) of (\d+)', l)) and m[1] == m[2] for l in L))

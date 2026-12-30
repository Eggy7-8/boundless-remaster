"""The two maps and the material that moves their water and clouds. Part of unreal_import.py; also runs by itself, in seconds: import.ps1 -Maps."""
import os
import unreal as u

def maps():
    src = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), 'extracted'); to = '/Game/Boundless'
    tools = u.AssetToolsHelpers.get_asset_tools(); mel = u.MaterialEditingLibrary; lib = u.EditorAssetLibrary; P = u.MaterialProperty
    tasks = []
    for name in ('unova', 'world'):
        t = u.AssetImportTask(); t.filename = f'{src}/map/{name}.png'; t.destination_path = to + '/map'; t.destination_name = 'T_' + name; t.automated = t.replace_existing = True; t.save = False; tasks.append(t)
    tools.import_asset_tasks(tasks); pictures = {n: u.load_asset(f'{to}/map/T_{n}') for n in ('unova', 'world')}
    for x in pictures.values():
        for k, v in dict(filter=u.TextureFilter.TF_TRILINEAR, compression_settings=u.TextureCompressionSettings.TC_BC7, mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, power_of_two_mode=u.TexturePowerOfTwoSetting.NONE,
                         lod_group=u.TextureGroup.TEXTUREGROUP_UI, srgb=True, never_stream=True, address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP).items(): x.set_editor_property(k, v)
    path = to + '/map/M_Map'
    if lib.does_asset_exist(path): lib.delete_asset(path)
    m = tools.create_asset('M_Map', to + '/map', u.Material, u.MaterialFactoryNew()); m.set_editor_property('material_domain', u.MaterialDomain.MD_UI); m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
    new = lambda c, x, y: mel.create_material_expression(m, c, x, y)
    def scalar(n, v, y): s = new(u.MaterialExpressionScalarParameter, -900, y); s.set_editor_property('parameter_name', n); s.set_editor_property('default_value', v); return s
    tex = new(u.MaterialExpressionTextureSampleParameter2D, -900, 0); tex.set_editor_property('parameter_name', 'Tex'); tex.set_editor_property('texture', pictures['unova']); tex.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    c = new(u.MaterialExpressionCustom, -400, 0); c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
    # Ink.a: 1 on land; on water 0.78 at the shore, 0 far out. Wide, High: the map's size in its own units
    c.set_editor_property('code', """struct FN { float At(float2 p) { float2 c = floor(p), f = p - c; f = f * f * (3 - 2 * f); float4 h = frac(sin(float4(dot(c, float2(127.1, 311.7)), dot(c + float2(1, 0), float2(127.1, 311.7)), dot(c + float2(0, 1), float2(127.1, 311.7)), dot(c + 1, float2(127.1, 311.7)))) * 43758.5453); return lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y); }
float Sum(float2 p) { return At(p) * 0.5 + At(p * 2.1 + 7) * 0.27 + At(p * 4.3 + 3) * 0.15 + At(p * 8.7) * 0.08; } } N;
float2 p = UV * float2(Wide, High); float3 c = pow(max(Ink, 0), 1 / 2.2);      // the canvas takes colours as the screen shows them
if (Alpha < 0.9)
{
    float s = saturate(Alpha / 0.78); float2 q = floor(p * 4) / 4; float wob = N.At(q * 0.55 + T * 0.12);
    float wave = frac(s * 3.2 + T * 0.16 + wob * 0.55); c = lerp(c, float3(0.62, 0.94, 0.95), smoothstep(0.86, 0.97, wave) * smoothstep(0.42, 0.9, s) * 0.6 * Light * Light);
    float a = N.At(q * float2(0.55, 1.5) + float2(T * 0.35, T * 0.10)), b = N.At(q * float2(0.70, 1.9) - float2(T * 0.28, -T * 0.07) + 31);
    c += float3(0.10, 0.15, 0.15) * step(0.74, a * 0.5 + b * 0.5) * (0.35 + 0.65 * s) * Light;
}
c *= 1 - 0.20 * Light * Light * smoothstep(0.50, 0.60, N.Sum(p * 0.021 + T * float2(0.010, 0.004) + 5));
float2 e = min(p, float2(Wide, High) - p); float rim = min(e.x, e.y); float puff = N.Sum(p * 0.075 + T * float2(0.030, 0.008)); float fog = smoothstep(0, 1, 1 - (rim - Fog * 0.35 + (puff - 0.5) * Fog * 1.7) / (Fog * 0.30));
float tone = N.Sum(p * 0.075 + T * float2(0.030, 0.008) + float2(0.09, 0.12)); float3 cloud = lerp(float3(0.74, 0.87, 0.93), float3(0.95, 0.99, 1.0), smoothstep(-0.07, 0.09, puff - tone + 0.02));
return lerp(c, cloud, Fog > 0 ? saturate(fog) : 0);""")
    ins = []
    pins = dict(UV=(new(u.MaterialExpressionTextureCoordinate, -900, -200), ''), T=(new(u.MaterialExpressionTime, -900, -120), ''), Ink=(tex, 'RGB'), Alpha=(tex, 'A'), Wide=(scalar('Wide', 360, 300), ''), High=(scalar('High', 248, 380), ''), Fog=(scalar('Fog', 26, 460), ''), Light=(scalar('Light', 1, 540), ''))
    for n in pins: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    for n, (e, out) in pins.items(): mel.connect_material_expressions(e, out, c, n)
    mel.connect_material_property(c, '', P.MP_EMISSIVE_COLOR); mel.connect_material_property(scalar('Show', 1, 640), '', P.MP_OPACITY); mel.recompile_material(m)
    for name, values in dict(unova=dict(Wide=360, High=248, Fog=19, Light=1), world=dict(Wide=823, High=640, Fog=0, Light=0.45)).items():
        path = f'{to}/map/MI_{name}'; i = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_' + name, to + '/map', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m); mel.set_material_instance_texture_parameter_value(i, 'Tex', pictures[name])
        for k, v in values.items(): mel.set_material_instance_scalar_parameter_value(i, k, v)
        mel.update_material_instance(i)
    lib.save_directory(to + '/map', only_if_is_dirty=False, recursive=True); u.log('REMASTER maps done')

maps()

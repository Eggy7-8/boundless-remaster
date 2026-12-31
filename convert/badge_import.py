"""The eight badges (convert/card.py), their gold and enamel, and the light behind them. Part of unreal_import.py; also runs by itself, in seconds: import.ps1 -Badges."""
import os
import unreal as u

def badges():
    src = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), 'extracted'); to = '/Game/Boundless/badge'
    tools = u.AssetToolsHelpers.get_asset_tools(); mel = u.MaterialEditingLibrary; lib = u.EditorAssetLibrary; P = u.MaterialProperty; files = sorted(os.listdir(src + '/badges')); tasks = []
    for f in files:
        if f.endswith('.png'): t = u.AssetImportTask(); t.filename = f'{src}/badges/{f}'; t.destination_path = to; t.destination_name = 'T_' + f[:-4]; t.automated = t.replace_existing = True; t.save = False; tasks.append(t)
    tools.import_asset_tasks(tasks); skins = {t.destination_name[2:]: u.load_asset(f'{to}/{t.destination_name}') for t in tasks}
    for x in skins.values():
        for k, v in dict(filter=u.TextureFilter.TF_TRILINEAR, compression_settings=u.TextureCompressionSettings.TC_BC7, mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, srgb=True, never_stream=True).items(): x.set_editor_property(k, v)
    def shader(name, code, pins, numbers):
        path = f'{to}/{name}'
        if lib.does_asset_exist(path): lib.delete_asset(path)
        m = tools.create_asset(name, to, u.Material, u.MaterialFactoryNew()); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', True)
        c = mel.create_material_expression(m, u.MaterialExpressionCustom, -300, 0); c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3); c.set_editor_property('code', code); wires = []
        for i, (n, (kind, out)) in enumerate(pins.items()): wires.append((n, mel.create_material_expression(m, kind, -900, i*120), out))
        for i, (n, v) in enumerate(numbers.items()): e = mel.create_material_expression(m, u.MaterialExpressionScalarParameter, -600, i*80); e.set_editor_property('parameter_name', n); e.set_editor_property('default_value', v); wires.append((n, e, ''))
        ins = []
        for n, *_ in wires: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        c.set_editor_property('inputs', ins)
        for n, e, out in wires:
            if isinstance(e, u.MaterialExpressionTextureSampleParameter2D): e.set_editor_property('parameter_name', 'Tex'); e.set_editor_property('texture', next(iter(skins.values()))); e.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_COLOR)
            if not mel.connect_material_expressions(e, out, c, n): u.log_error(f'REMASTER {name}: {n} is not joined')
        mel.connect_material_property(c, '', P.MP_EMISSIVE_COLOR); mel.recompile_material(m); return m
    # a studio of its own for it to mirror: a soft light above, a dark floor with an aqua rim, and strips of light that run over it as it turns
    metal = shader('M_Badge', """float3 n = normalize(N), v = normalize(V); if (dot(n, v) < 0) n = -n;
float3 r = reflect(-v, n), at = L / 100; float3 c = Ink * Shade;
float gold = smoothstep(0.10, 0.45, (min(c.r, c.g) - c.b) / max(max(c.r, c.g), 0.02)) * smoothstep(0.35, 0.6, c.g / max(c.r, 0.02));
float side = r.x * 1.1 + r.z * 0.35 + at.x * 0.55 + at.z * 0.30;      // where on a flat face too, or all of it would light up at once
float strip = smoothstep(0.13, 0.03, abs(side - 0.30)) + 0.55 * smoothstep(0.05, 0.015, abs(side - 0.52)) + 0.35 * smoothstep(0.16, 0.05, abs(side + 0.55));
float sky = smoothstep(-0.5, 0.9, r.z), rim = pow(1 - saturate(dot(n, v)), 2.5);
float3 env = lerp(float3(0.10, 0.13, 0.16), float3(1.0, 0.97, 0.92), sky);
float lit = 0.42 + 0.58 * saturate(dot(n, normalize(float3(-0.45, 0.65, 0.75))));
float3 metal = c * (0.45 * lit + 1.15 * env * lit) + float3(1.0, 0.86, 0.50) * strip * 0.50 * (0.3 + c.r);
float3 glass = c * (0.55 + 0.75 * lit) + float3(0.85, 0.95, 1.0) * strip * 0.16;
return lerp(lerp(glass, metal, gold) + float3(0.10, 0.62, 0.58) * rim * 0.55, 3.2, White);""",
        dict(N=(u.MaterialExpressionVertexNormalWS, ''), V=(u.MaterialExpressionCameraVectorWS, ''), L=(u.MaterialExpressionLocalPosition, ''), Ink=(u.MaterialExpressionTextureSampleParameter2D, 'RGB'), Shade=(u.MaterialExpressionVertexColor, '')), dict(White=0))
    # Power: how much light there is; Burst: how far the ring has got, in metres
    shader('M_BadgeRoom', """float2 p = (UV - 0.5) * float2(24, 12); float d = length(p), a = atan2(p.y, p.x); float3 aqua = float3(0.05, 0.62, 0.58);
float soft = 0; for (int i = 0; i < 3; i++) soft += (0.5 + 0.5 * sin(a * (5 + i * 4) + T * (0.10 + 0.06 * i) * (i == 1 ? -1 : 1) + i * 2)) / 3;
float3 c = float3(0.0016, 0.0022, 0.0030) + aqua * (0.11 * exp(-d * 1.7) + 0.050 * soft * soft * smoothstep(0.2, 0.9, d) * exp(-d * 0.55)) * Power;
float2 g = abs(frac(p * 2.5) - 0.5); c += aqua * 0.012 * smoothstep(0.485, 0.5, max(g.x, g.y)) * exp(-d * 0.3);
float w = fwidth(d) * 1.2; float2 rings = float2(0.61, 0.69);
c += aqua * 0.30 * Power * smoothstep(w, 0, abs(d - rings.x) - 0.002) * step(0.25, frac(a / 6.28318 * 3 + T * 0.03));
c += aqua * 0.34 * Power * step(abs(d - rings.y), 0.022) * step(0.72, frac(a / 6.28318 * 60 - T * 0.25));
c += lerp(float3(1, 1, 1), aqua, 0.45) * 1.1 * smoothstep(0.10 + Burst * 0.05, 0, abs(d - Burst)) * step(0.01, Burst) * saturate(1 - Burst / 3.6);
return c;""", dict(UV=(u.MaterialExpressionTextureCoordinate, ''), T=(u.MaterialExpressionTime, '')), dict(Power=1, Burst=0))
    pipe = u.InterchangeGenericAssetsPipeline(); pipe.material_pipeline.set_editor_property('import_materials', False); pipe.material_pipeline.texture_pipeline.set_editor_property('import_textures', False)
    pipe.mesh_pipeline.set_editor_property('collision', False); pipe.mesh_pipeline.set_editor_property('build_nanite', False); looks = {}; bad = 0
    for k, x in skins.items():
        path = f'{to}/MI_{k}'; i = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_' + k, to, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, metal); mel.set_material_instance_texture_parameter_value(i, 'Tex', x); mel.update_material_instance(i); looks[k] = i
    for f in files:
        if not f.endswith('.glb'): continue
        path = f'{to}/{f[:-4]}'
        if lib.does_asset_exist(path): lib.delete_asset(path)
        p = u.ImportAssetParameters(); p.is_automated = True; p.replace_existing = True; p.override_pipelines = [u.SoftObjectPath(pipe.get_path_name())]
        u.InterchangeManager.get_interchange_manager_scripted().import_asset(to, u.InterchangeManager.create_source_data(f'{src}/badges/{f}'), p); mesh = u.load_asset(path)
        if not mesh: u.log_error('REMASTER no mesh from ' + f); bad += 1; continue
        slots = []
        for s in mesh.static_materials: s.set_editor_property('material_interface', looks[str(s.material_slot_name)]); slots.append(s)
        mesh.set_editor_property('static_materials', slots)
    for old in ('badge_case', 'badge_lid'):
        if lib.does_asset_exist('/Game/Boundless/ui/T_' + old): lib.delete_asset('/Game/Boundless/ui/T_' + old)      # the first scene's
    lib.save_directory(to, only_if_is_dirty=False, recursive=True); b = u.load_asset(to + '/badge2').get_bounding_box(); u.log(f'REMASTER badges done, {bad} problems, badge2 {b.min} {b.max}')

badges()

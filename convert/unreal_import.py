"""Turns extracted/ into Unreal assets under /Game/Boundless. Run inside Unreal: see notes/HOW-TO.md."""
import hashlib, json, os
import unreal as u
SRC = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), 'extracted'); TO = '/Game/Boundless'
tools = u.AssetToolsHelpers.get_asset_tools(); mel = u.MaterialEditingLibrary; lib = u.EditorAssetLibrary
mats = json.load(open(SRC + '/materials.json'))

def textures(folder):
    tasks = []
    for f in sorted(os.listdir(f'{SRC}/{folder}')):
        t = u.AssetImportTask(); t.filename = f'{SRC}/{folder}/{f}'; t.destination_path = f'{TO}/{folder}'; t.destination_name = 'T_' + f[:-4]
        t.automated = t.replace_existing = True; t.save = False; tasks.append(t)
    tools.import_asset_tasks(tasks); out = {}
    A = dict(wrap=u.TextureAddress.TA_WRAP, clamp=u.TextureAddress.TA_CLAMP, mirror=u.TextureAddress.TA_MIRROR)
    for t in tasks:
        x = u.load_asset(f'{t.destination_path}/{t.destination_name}'); key = t.destination_name[2:]; w = mats.get(key, {}).get('wrap', ('clamp', 'clamp'))
        for k, v in dict(filter=u.TextureFilter.TF_NEAREST, mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS, compression_settings=u.TextureCompressionSettings.TC_EDITOR_ICON,
                         lod_group=u.TextureGroup.TEXTUREGROUP_PIXELS2D, srgb=True, never_stream=True, address_x=A[w[0]], address_y=A[w[1]]).items(): x.set_editor_property(k, v)
        out[key] = x
    return out

def master(name, blend, sprite=False):
    """texture x vertex colour, rough and matt; `Glow` lights it by itself. Sprites pick a frame out of a strip."""
    path = f'{TO}/{name}'
    if lib.does_asset_exist(path): lib.delete_asset(path)
    m = tools.create_asset(name, TO, u.Material, u.MaterialFactoryNew()); P = u.MaterialProperty
    m.set_editor_property('two_sided', True); m.set_editor_property('blend_mode', blend)
    new = lambda c, x, y: mel.create_material_expression(m, c, x, y); join = mel.connect_material_expressions
    def scalar(n, v, x, y): s = new(u.MaterialExpressionScalarParameter, x, y); s.set_editor_property('parameter_name', n); s.set_editor_property('default_value', v); return s
    tex = new(u.MaterialExpressionTextureSampleParameter2D, -600, 0); tex.set_editor_property('parameter_name', 'Tex')
    tex.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_COLOR); tex.set_editor_property('texture', u.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
    if sprite:
        c = new(u.MaterialExpressionCustom, -900, 0); c.set_editor_property('code', 'return float2((Frame + (Flip > 0.5 ? 1 - UV.x : UV.x)) / Frames, UV.y);')
        c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT2)
        ins = []
        for n in ('UV', 'Frame', 'Frames', 'Flip'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        c.set_editor_property('inputs', ins); join(new(u.MaterialExpressionTextureCoordinate, -1200, 0), '', c, 'UV')
        for i, (n, v) in enumerate((('Frame', 0), ('Frames', 1), ('Flip', 0))): join(scalar(n, v, -1200, 100 + i*100), '', c, n)
        join(c, '', tex, 'UVs'); base, out = tex, 'RGB'
    else:
        base = new(u.MaterialExpressionMultiply, -300, 0); join(tex, 'RGB', base, 'A'); join(new(u.MaterialExpressionVertexColor, -600, 300), '', base, 'B'); out = ''
    glow = new(u.MaterialExpressionMultiply, -100, 200); own = scalar('Glow', 0, -300, 300); join(base, out, glow, 'A'); join(own, '', glow, 'B'); mel.connect_material_property(glow, '', P.MP_EMISSIVE_COLOR)
    rest = new(u.MaterialExpressionSubtract, -50, 0); join(base, out, rest, 'A'); join(glow, '', rest, 'B'); mel.connect_material_property(rest, '', P.MP_BASE_COLOR)    # what glows is not lit as well
    if sprite:      # pushes the top sideways, so that people at the screen's sides don't lean with the perspective
        up = new(u.MaterialExpressionCustom, -600, 700); up.set_editor_property('code', 'return float3(Lean * (1 - UV.y), 0, 0);'); up.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3); ins = []
        for n in ('UV', 'Lean'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        up.set_editor_property('inputs', ins); join(new(u.MaterialExpressionTextureCoordinate, -900, 700), '', up, 'UV'); join(scalar('Lean', 0, -900, 800), '', up, 'Lean'); mel.connect_material_property(up, '', P.MP_WORLD_POSITION_OFFSET)
    for n, v, p in (('Rough', 1, P.MP_ROUGHNESS), ('Shine', 0, P.MP_SPECULAR)): mel.connect_material_property(scalar(n, v, -300, 400), '', p)
    if blend == u.BlendMode.BLEND_MASKED: mel.connect_material_property(tex, 'A', P.MP_OPACITY_MASK)
    if blend == u.BlendMode.BLEND_TRANSLUCENT:
        a = new(u.MaterialExpressionMultiply, -100, 500); join(tex, 'A', a, 'A'); join(scalar('Alpha', 1, -300, 600), '', a, 'B'); mel.connect_material_property(a, '', P.MP_OPACITY)
        m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE)
    mel.recompile_material(m); return m

def around():
    """What lies around a room: dusk blue with slow, faint slanting bands."""
    path = TO + '/M_Around'
    if lib.does_asset_exist(path): lib.delete_asset(path)
    m = tools.create_asset('M_Around', TO, u.Material, u.MaterialFactoryNew()); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); c = mel.create_material_expression(m, u.MaterialExpressionCustom, -300, 0)
    c.set_editor_property('code', 'float band = smoothstep(0.46, 0.54, abs(frac((UV.x + UV.y) * 14 + T * 0.02) * 2 - 1)); return lerp(float3(0.010, 0.016, 0.034), float3(0.014, 0.023, 0.046), band);')
    c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3); ins = []
    for n in ('UV', 'T'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    for n, k in (('UV', u.MaterialExpressionTextureCoordinate), ('T', u.MaterialExpressionTime)): mel.connect_material_expressions(mel.create_material_expression(m, k, -600, 0), '', c, n)
    mel.connect_material_property(c, '', u.MaterialProperty.MP_EMISSIVE_COLOR); mel.recompile_material(m)

def clouds():
    """Shadows of clouds that drift over the land: how much of the sun gets through."""
    path = TO + '/M_Clouds'
    if lib.does_asset_exist(path): return
    m = tools.create_asset('M_Clouds', TO, u.Material, u.MaterialFactoryNew()); m.set_editor_property('material_domain', u.MaterialDomain.MD_LIGHT_FUNCTION); c = mel.create_material_expression(m, u.MaterialExpressionCustom, -300, 0)
    c.set_editor_property('code', """float2 p = UV * 0.55 + T * float2(0.012, 0.005); float n = 0, a = 0.5;
for (int i = 0; i < 4; i++) { float2 c = floor(p), f = p - c; f = f * f * (3 - 2 * f); float4 h = frac(sin(float4(dot(c, float2(127.1, 311.7)), dot(c + float2(1, 0), float2(127.1, 311.7)), dot(c + float2(0, 1), float2(127.1, 311.7)), dot(c + 1, float2(127.1, 311.7)))) * 43758.5453);
n += a * lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y); p = p * 2.03 + 17; a *= 0.5; }
return lerp(1, 0.35, smoothstep(0.50, 0.60, n));""")
    c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT1); ins = []
    for n in ('UV', 'T'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    for n, k in (('UV', u.MaterialExpressionTextureCoordinate), ('T', u.MaterialExpressionTime)): mel.connect_material_expressions(mel.create_material_expression(m, k, -600, 0), '', c, n)
    mel.connect_material_property(c, '', u.MaterialProperty.MP_EMISSIVE_COLOR); mel.recompile_material(m)

clouds(); around(); T = textures('textures'); S = textures('sprites'); textures('ui'); W = textures('mons')
B = u.BlendMode; base = dict(opaque=master('M_Opaque', B.BLEND_OPAQUE), cutout=master('M_Cutout', B.BLEND_MASKED), glass=master('M_Glass', B.BLEND_TRANSLUCENT)); figure = master('M_Sprite', B.BLEND_MASKED, True)
def instance(name, parent, tex, sides=3, **values):
    path = f'{TO}/materials/{name}'; i = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, TO + '/materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, parent); mel.set_material_instance_texture_parameter_value(i, 'Tex', tex)
    o = i.get_editor_property('base_property_overrides'); o.set_editor_property('override_two_sided', sides != 3); o.set_editor_property('two_sided', sides == 3); i.set_editor_property('base_property_overrides', o)    # the DS hides backs too
    for k, v in values.items(): mel.set_material_instance_scalar_parameter_value(i, k, v)
    mel.update_material_instance(i); return i
I = {k: instance('MI_' + k, base[m['kind']], T[k], m['sides'], Glow=m['glow'], **({'Alpha': m['alpha']} if m['kind'] == 'glass' else {})) for k, m in mats.items()}
frames = {k: v['frames'] for k, v in json.load(open(SRC + '/game/scenes.json', encoding='utf8'))['sprites'].items()}
for k, x in S.items(): instance('MI_sprite_' + k, figure, x, Frames=frames[k])
for k, x in W.items(): instance('MI_mon_' + k, figure, x)

pipe = u.InterchangeGenericAssetsPipeline(); pipe.material_pipeline.set_editor_property('import_materials', False); pipe.material_pipeline.texture_pipeline.set_editor_property('import_textures', False)
pipe.mesh_pipeline.set_editor_property('collision', False); pipe.mesh_pipeline.set_editor_property('build_nanite', False)
manager = u.InterchangeManager.get_interchange_manager_scripted(); bad = 0
for f in sorted(os.listdir(SRC + '/meshes')):
    path = f'{TO}/meshes/{f[:-4]}'; mark = hashlib.md5(open(f'{SRC}/meshes/{f}', 'rb').read()).hexdigest()
    if lib.does_asset_exist(path) and lib.get_metadata_tag(u.load_asset(path), 'Source') == mark: continue    # as it was
    p = u.ImportAssetParameters(); p.is_automated = True; p.replace_existing = True; p.override_pipelines = [u.SoftObjectPath(pipe.get_path_name())]
    manager.import_asset(f'{TO}/meshes', u.InterchangeManager.create_source_data(f'{SRC}/meshes/{f}'), p); mesh = u.load_asset(path)
    if not mesh: u.log_error('REMASTER no mesh from ' + f); bad += 1; continue
    slots = []                      # all at once: Unreal rebuilds the model's light data at every change
    for s in mesh.static_materials:
        k = str(s.material_slot_name)
        if k in I: s.set_editor_property('material_interface', I[k])
        else: u.log_error(f'REMASTER {f}: no material {k}'); bad += 1
        slots.append(s)
    mesh.set_editor_property('static_materials', slots); lib.set_metadata_tag(mesh, 'Source', mark)
lib.save_directory(TO, only_if_is_dirty=False, recursive=True)
b = u.load_asset(TO + '/meshes/map279').get_bounding_box(); u.log(f'REMASTER done, {bad} problems, map279 {b.min} {b.max}')

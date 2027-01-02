"""Turns extracted/ into Unreal assets under /Game/Boundless. Run inside Unreal: see notes/HOW-TO.md."""
import hashlib, json, os, re
import unreal as u
SRC = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), 'extracted'); TO = '/Game/Boundless'
tools = u.AssetToolsHelpers.get_asset_tools(); mel = u.MaterialEditingLibrary; lib = u.EditorAssetLibrary
mats = json.load(open(SRC + '/materials.json'))

def textures(folder):
    tasks = []
    for f in sorted(os.listdir(f'{SRC}/{folder}')):
        source = f'{SRC}/{folder}/{f}'
        enhanced = f'{SRC}/field2x/{f}'
        if folder == 'textures' and os.path.isfile(enhanced) and os.path.getmtime(enhanced) >= os.path.getmtime(source): source = enhanced
        t = u.AssetImportTask(); t.filename = source; t.destination_path = f'{TO}/{folder}'; t.destination_name = 'T_' + f[:-4]
        t.automated = t.replace_existing = True; t.save = False; tasks.append(t)
    tools.import_asset_tasks(tasks); out = {}
    A = dict(wrap=u.TextureAddress.TA_WRAP, clamp=u.TextureAddress.TA_CLAMP, mirror=u.TextureAddress.TA_MIRROR)
    for t in tasks:
        x = u.load_asset(f'{t.destination_path}/{t.destination_name}'); key = t.destination_name[2:]; w = mats.get(key, {}).get('wrap', ('clamp', 'clamp'))
        for k, v in dict(filter=u.TextureFilter.TF_NEAREST, mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS, compression_settings=u.TextureCompressionSettings.TC_EDITOR_ICON,
                         lod_group=u.TextureGroup.TEXTUREGROUP_PIXELS2D, srgb=True, never_stream=True, address_x=A[w[0]], address_y=A[w[1]]).items(): x.set_editor_property(k, v)
        out[key] = x
    return out

def master(name, blend, sprite=False, field=None, sky=False):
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
        join(c, '', tex, 'UVs'); base, out = new(u.MaterialExpressionLinearInterpolate, -350, 0), ''; ink = new(u.MaterialExpressionConstant3Vector, -600, 200); ink.set_editor_property('constant', u.LinearColor(0.30, 0.58, 0.60))
        join(tex, 'RGB', base, 'A'); join(ink, '', base, 'B'); join(scalar('Pale', 0, -600, 280), '', base, 'Alpha')      # Pale: how much of it is only its shape, as while evolving
    else:
        src, src_out = tex, 'RGB'
        if sky:
            over = new(u.MaterialExpressionTextureSampleParameter2D, -600, -320); over.set_editor_property('parameter_name', 'Overcast')
            over.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_COLOR); over.set_editor_property('texture', u.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
            mix = new(u.MaterialExpressionLinearInterpolate, -450, -140)
            join(tex, 'RGB', mix, 'A'); join(over, 'RGB', mix, 'B'); join(scalar('OvercastMix', 0, -650, -140), '', mix, 'Alpha')
            src, src_out = mix, ''
        base = new(u.MaterialExpressionMultiply, -300, 0); join(src, src_out, base, 'A'); join(new(u.MaterialExpressionVertexColor, -600, 300), '', base, 'B'); out = ''
    if not sprite and not sky and field != 'water' and blend != u.BlendMode.BLEND_TRANSLUCENT:
        wet = new(u.MaterialExpressionCollectionParameter, -550, 480)
        wet.set_editor_property('collection', wind); wet.set_editor_property('parameter_name', 'Wetness')
        wet_tint = new(u.MaterialExpressionCustom, -180, -40)
        wet_tint.set_editor_property('code', 'return lerp(Ink, Ink * 0.72, Wet * 0.65);')
        wet_tint.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
        ins = []
        for n in ('Ink', 'Wet'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        wet_tint.set_editor_property('inputs', ins); join(base, out, wet_tint, 'Ink'); join(wet, '', wet_tint, 'Wet')
        base, out = wet_tint, ''
    if field:
        def custom(code, output, pins, x, y):
            c = new(u.MaterialExpressionCustom, x, y)
            c.set_editor_property('code', code); c.set_editor_property('output_type', output)
            inputs = []
            for n in pins:
                i = u.CustomInput(); i.set_editor_property('input_name', n); inputs.append(i)
            c.set_editor_property('inputs', inputs)
            for n, expr in pins.items(): join(expr, '', c, n)
            return c
        uv = new(u.MaterialExpressionTextureCoordinate, -1600, 0)
        time = new(u.MaterialExpressionTime, -1600, 150)
        where = new(u.MaterialExpressionWorldPosition, -1600, 300)
        if field == 'water':
            pixels = new(u.MaterialExpressionVectorParameter, -1600, -150)
            pixels.set_editor_property('parameter_name', 'WaterPixels'); pixels.set_editor_property('default_value', u.LinearColor(32, 32, 0, 0))
            pins = dict(UV=uv, T=time, Pixels=pixels, Pos=where)
            flow = custom("""float2 p = Pixels.xy;
float2 world = Pos.xy * 0.018;
float curl = sin(world.y * 1.6 - T * 1.9 + cos(world.x - T * 0.65));
float ripple = cos(world.x * 1.3 + T * 1.12 + sin(world.y + T * 0.9));
return UV + float2(curl * 0.72 + ripple * 0.32, -T * 2.35 + ripple * 0.38) / p;""", u.CustomMaterialOutputType.CMOT_FLOAT2, pins, -1150, -120)
            join(flow, '', tex, 'UVs')
            tint = custom("""float2 p = floor(Pos.xy / 5);
float a = sin(dot(p, float2(0.31, 0.23)) - T * 1.45 + sin(p.y * 0.21 + T * 0.55));
float b = sin(dot(p, float2(-0.20, 0.37)) + T * 0.90);
float white = smoothstep(0.13, 0.67, min(Ink.r, min(Ink.g, Ink.b)));
float3 subdued = Ink * float3(0.37, 0.56, 0.66);
return lerp(Ink, subdued, white * 0.88) * (0.97 + 0.22 * smoothstep(0.5, 1.0, a) * smoothstep(0.12, 0.94, b));""", u.CustomMaterialOutputType.CMOT_FLOAT3, dict(Ink=base, Pos=where, T=time), -180, -140)
            base, out = tint, ''
        elif field == 'belt':       # the conveyor belts in Clay's mine: their picture goes by once a second
            join(custom('return UV + float2(0, frac(T));', u.CustomMaterialOutputType.CMOT_FLOAT2, dict(UV=uv, T=time), -1150, -120), '', tex, 'UVs')
        else:
            pins = dict(UV=uv, Pos=where, T=time)
            wave = """float phase = dot(Pos.xy, float2(0.006, 0.004));
float2 sway = float2(sin(phase + T * 1.76), cos(phase * 0.8 + T * 1.23));"""
            if field == 'grass':
                pins['Layer'] = scalar('Layer', 1, -1600, 420)
                for i in range(4):
                    foot = new(u.MaterialExpressionCollectionParameter, -1600, 540 + i*120)
                    foot.set_editor_property('collection', wind); foot.set_editor_property('parameter_name', f'Foot{i}'); pins[f'P{i}'] = foot
                wave += """
float4 feet[4] = {P0, P1, P2, P3};
float2 bend = 0;
float dip = 0;
[unroll] for (int i = 0; i != 4; ++i) {
    float3 off = Pos - feet[i].xyz;
    float weight = (1 - smoothstep(15, 110, length(float3(off.xy, off.z * 0.55)))) * feet[i].w;
    bend += float2(off.x * 0.68, off.y * 0.32) * weight;
    dip = max(dip, weight);
}
return float3(sway * (3.8 + 4 * dip) + bend, -15 * dip + 4 * sin(phase + T*2.1)) * Layer;"""
            else:
                wave += '\nreturn float3(sway * (7.0 * saturate(1 - UV.y)), 0);'
            wpo = custom(wave, u.CustomMaterialOutputType.CMOT_FLOAT3, pins, -1050, 360)
            mel.connect_material_property(wpo, '', P.MP_WORLD_POSITION_OFFSET)
    glow = new(u.MaterialExpressionMultiply, -100, 200); own = scalar('Glow', 0, -300, 300); join(base, out, glow, 'A'); join(own, '', glow, 'B'); mel.connect_material_property(glow, '', P.MP_EMISSIVE_COLOR)
    rest = new(u.MaterialExpressionSubtract, -50, 0); join(base, out, rest, 'A'); join(glow, '', rest, 'B'); mel.connect_material_property(rest, '', P.MP_BASE_COLOR)    # what glows is not lit as well
    if sprite:      # pushes the top sideways, so that people at the screen's sides don't lean with the perspective
        up = new(u.MaterialExpressionCustom, -600, 700); up.set_editor_property('code', 'return float3(Lean * (1 - UV.y), 0, 0);'); up.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3); ins = []
        for n in ('UV', 'Lean'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        up.set_editor_property('inputs', ins); join(new(u.MaterialExpressionTextureCoordinate, -900, 700), '', up, 'UV'); join(scalar('Lean', 0, -900, 800), '', up, 'Lean'); mel.connect_material_property(up, '', P.MP_WORLD_POSITION_OFFSET)
    if sprite:      # under a pipe: the higher up, the further back in depth, so that a head doesn't come through it, and the ground still lies behind the feet
        deep = new(u.MaterialExpressionCustom, -600, 900); deep.set_editor_property('code', 'return Under * (1 - UV.y) * 190;'); deep.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT1); ins = []
        for n in ('UV', 'Under'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        deep.set_editor_property('inputs', ins); join(new(u.MaterialExpressionTextureCoordinate, -900, 900), '', deep, 'UV'); join(scalar('Under', 0, -900, 1000), '', deep, 'Under'); mel.connect_material_property(deep, '', P.MP_PIXEL_DEPTH_OFFSET)
    if not sprite and not sky and field != 'water' and blend != u.BlendMode.BLEND_TRANSLUCENT:
        wet_p = new(u.MaterialExpressionCollectionParameter, -550, 560)
        wet_p.set_editor_property('collection', wind); wet_p.set_editor_property('parameter_name', 'Wetness')
        for n, expr, p in (('Rough', 'lerp(Base, 0.24, Wet)', P.MP_ROUGHNESS), ('Shine', 'Base + Wet * 0.35', P.MP_SPECULAR)):
            c = new(u.MaterialExpressionCustom, -150, 420); c.set_editor_property('code', expr); c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT1)
            ins = []
            for pn in ('Base', 'Wet'): i = u.CustomInput(); i.set_editor_property('input_name', pn); ins.append(i)
            c.set_editor_property('inputs', ins); join(scalar(n, 1 if n == 'Rough' else 0, -350, 400), '', c, 'Base'); join(wet_p, '', c, 'Wet'); mel.connect_material_property(c, '', p)
    else:
        for n, v, p in (('Rough', 1, P.MP_ROUGHNESS), ('Shine', 0, P.MP_SPECULAR)): mel.connect_material_property(scalar(n, v, -300, 400), '', p)
    if blend == u.BlendMode.BLEND_MASKED: mel.connect_material_property(tex, 'A', P.MP_OPACITY_MASK)
    if blend == u.BlendMode.BLEND_TRANSLUCENT:
        a = new(u.MaterialExpressionMultiply, -100, 500); join(tex, 'A', a, 'A'); join(scalar('Alpha', 1, -300, 600), '', a, 'B'); mel.connect_material_property(a, '', P.MP_OPACITY)
        m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE)
    mel.recompile_material(m); return m

def around():
    """What lies around a room: the dark, a little blue close to it."""
    path = TO + '/M_Around'
    if lib.does_asset_exist(path): lib.delete_asset(path)
    m = tools.create_asset('M_Around', TO, u.Material, u.MaterialFactoryNew()); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); c = mel.create_material_expression(m, u.MaterialExpressionCustom, -300, 0)
    c.set_editor_property('code', 'float d = length(UV - .5) * 9; return lerp(float3(0.016, 0.025, 0.050), float3(0.0025, 0.0040, 0.0095), smoothstep(.1, 1.0, d)) + 0*T;')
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

def reflect_master():
    """Water surface reflection of a sprite: mirrored Y, cool-tinted, rippling and translucent."""
    path = f'{TO}/M_SpriteReflect'
    if lib.does_asset_exist(path): lib.delete_asset(path)
    m = tools.create_asset('M_SpriteReflect', TO, u.Material, u.MaterialFactoryNew()); P = u.MaterialProperty
    m.set_editor_property('two_sided', True); m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE)
    new = lambda c, x, y: mel.create_material_expression(m, c, x, y); join = mel.connect_material_expressions
    def scalar(n, v, x, y): s = new(u.MaterialExpressionScalarParameter, x, y); s.set_editor_property('parameter_name', n); s.set_editor_property('default_value', v); return s
    tex = new(u.MaterialExpressionTextureSampleParameter2D, -550, 0); tex.set_editor_property('parameter_name', 'Tex')
    tex.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_COLOR); tex.set_editor_property('texture', u.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
    c = new(u.MaterialExpressionCustom, -850, 0)
    c.set_editor_property('code', 'float u = Flip > 0.5 ? 1 - UV.x : UV.x; u += sin(UV.y * 22 + T * 4.2) * 0.014; return float2((Frame + saturate(u)) / Frames, 1 - UV.y);')
    c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT2)
    ins = []
    for n in ('UV', 'Frame', 'Frames', 'Flip', 'T'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins); join(new(u.MaterialExpressionTextureCoordinate, -1150, 0), '', c, 'UV'); join(new(u.MaterialExpressionTime, -1150, 420), '', c, 'T')
    for i, (n, v) in enumerate((('Frame', 0), ('Frames', 1), ('Flip', 0))): join(scalar(n, v, -1150, 100 + i*100), '', c, n)
    join(c, '', tex, 'UVs')
    tint = new(u.MaterialExpressionMultiply, -250, 0); cool = new(u.MaterialExpressionConstant3Vector, -550, 220); cool.set_editor_property('constant', u.LinearColor(0.58, 0.78, 0.90))
    join(tex, 'RGB', tint, 'A'); join(cool, '', tint, 'B'); mel.connect_material_property(tint, '', P.MP_BASE_COLOR)
    eg = new(u.MaterialExpressionMultiply, -150, 120); join(tint, '', eg, 'A'); join(scalar('Glow', 0.45, -350, 160), '', eg, 'B'); mel.connect_material_property(eg, '', P.MP_EMISSIVE_COLOR)
    op = new(u.MaterialExpressionMultiply, -250, 260); join(tex, 'A', op, 'A'); join(scalar('Alpha', 0.44, -550, 340), '', op, 'B'); mel.connect_material_property(op, '', P.MP_OPACITY)
    for n, v, p in (('Rough', 1, P.MP_ROUGHNESS), ('Shine', 0, P.MP_SPECULAR)): mel.connect_material_property(scalar(n, v, -250, 440), '', p)
    mel.recompile_material(m); return m

def wind_collection():
    path = TO + '/MPC_FieldWind'
    m = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MPC_FieldWind', TO, u.MaterialParameterCollection, u.MaterialParameterCollectionFactoryNew())
    if [str(s.get_editor_property('parameter_name')) for s in m.get_editor_property('scalar_parameters')] == ['Wetness'] and len(m.get_editor_property('vector_parameters')) == 4: return m      # new ones get new ids, and every HD material that holds the old ids turns grey
    values = []
    for i in range(4):
        v = u.CollectionVectorParameter()
        v.set_editor_property('parameter_name', f'Foot{i}'); v.set_editor_property('default_value', u.LinearColor(0, 0, 0, 0))
        values.append(v)
    m.set_editor_property('vector_parameters', values)
    wet = u.CollectionScalarParameter(); wet.set_editor_property('parameter_name', 'Wetness'); wet.set_editor_property('default_value', 0.0)
    m.set_editor_property('scalar_parameters', [wet])
    return m

wind = wind_collection()
clouds(); around(); T = textures('textures'); S = textures('sprites')
for k, x in textures('ui').items():
    if k.startswith('boot_') or k == 'badges': x.set_editor_property('mip_gen_settings', u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE); x.set_editor_property('filter', u.TextureFilter.TF_TRILINEAR)      # drawn smooth, at any size
W = textures('mons'); [exec(open(f'{os.path.dirname(SRC)}/convert/{f}_import.py', encoding='utf8').read()) for f in ('map', 'badge', 'title')]
B = u.BlendMode; base = dict(opaque=master('M_Opaque', B.BLEND_OPAQUE), cutout=master('M_Cutout', B.BLEND_MASKED), glass=master('M_Glass', B.BLEND_TRANSLUCENT)); sky_mat = master('M_Sky', B.BLEND_OPAQUE, sky=True); figure = master('M_Sprite', B.BLEND_MASKED, True); reflect_master()
def field_material(name):
    if re.search(r'_(kawa_soko|ike01|kawa01[ab]|c13_kawa0[13]|mizu_sita2|sea_mizu1|17water01)_', name, re.I): return 'water'
    if '_in27_bc01_' in name: return 'belt'
    if re.search(r'_kusa_ec[123]s?_', name, re.I): return 'grass'
    if re.search(r'_(ki03ax|C12_ki01|54ki02a[xy])_', name, re.I): return 'crown'
field_mats = {}
for kind, blend in (('opaque', B.BLEND_OPAQUE), ('cutout', B.BLEND_MASKED), ('glass', B.BLEND_TRANSLUCENT)):
    for field in {field_material(k) for k, m in mats.items() if m['kind'] == kind} - {None}:
        field_mats[kind, field] = master(f'M_{field.title()}{kind.title()}', blend, field=field)

def instance(name, parent, tex, sides=3, pixels=None, **values):
    path = f'{TO}/materials/{name}'; i = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, TO + '/materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, parent); mel.set_material_instance_texture_parameter_value(i, 'Tex', tex)
    o = i.get_editor_property('base_property_overrides'); o.set_editor_property('override_two_sided', sides != 3); o.set_editor_property('two_sided', sides == 3); i.set_editor_property('base_property_overrides', o)    # the DS hides backs too
    for k, v in values.items(): mel.set_material_instance_scalar_parameter_value(i, k, v)
    if pixels:
        mel.set_material_instance_vector_parameter_value(i, 'WaterPixels', u.LinearColor(*pixels, 0, 0))
    mel.update_material_instance(i); return i
I = {}
for k, m in mats.items():
    field = field_material(k); kind = m['kind']
    values = {'Alpha': m['alpha']} if kind == 'glass' else {}
    if field == 'grass':
        values['Layer'] = (1, 0.74, 0.24)[int(re.search(r'_kusa_ec([123])', k, re.I)[1]) - 1]
    elif field == 'water':
        values.update(Rough=1, Shine=0)
    parent = sky_mat if k == 'clearing_sky' else field_mats.get((kind, field), base[kind])
    I[k] = instance('MI_' + k, parent, T[k], m['sides'], m['size'] if field == 'water' else None, Glow=m['glow'], **values)
frames = {k: v['frames'] for k, v in json.load(open(SRC + '/game/scenes.json', encoding='utf8'))['sprites'].items()}
for k, x in S.items(): instance('MI_sprite_' + k, figure, x, Frames=frames[k])
for k, x in W.items(): instance('MI_mon_' + k, figure, x)

pipe = u.InterchangeGenericAssetsPipeline(); pipe.material_pipeline.set_editor_property('import_materials', False); pipe.material_pipeline.texture_pipeline.set_editor_property('import_textures', False)
pipe.mesh_pipeline.set_editor_property('collision', False); pipe.mesh_pipeline.set_editor_property('build_nanite', False)
manager = u.InterchangeManager.get_interchange_manager_scripted(); bad = 0
for f in sorted(os.listdir(SRC + '/meshes')):
    path = f'{TO}/meshes/{f[:-4]}'; mark = hashlib.md5(open(f'{SRC}/meshes/{f}', 'rb').read()).hexdigest()
    if lib.does_asset_exist(path) and lib.get_metadata_tag(u.load_asset(path), 'Source') == mark: continue    # as it was
    if lib.does_asset_exist(path): lib.delete_asset(path)      # over an old one, materials it no longer has would stay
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

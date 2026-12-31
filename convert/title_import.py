"""The title screen's sky, wet stone and light. Part of unreal_import.py; also runs by itself, in seconds: import.ps1 -Title."""
import unreal as u

def title():
    to = '/Game/Boundless/title'; tools = u.AssetToolsHelpers.get_asset_tools(); mel = u.MaterialEditingLibrary; lib = u.EditorAssetLibrary; P = u.MaterialProperty; B = u.BlendMode
    noise = '''struct Fn { float h(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
float fbm(float2 p) { float v = 0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * n(p); p = p * 2.03 + 17.1; a *= 0.5; } return v; } } F;
'''
    def shader(name, code, blend, numbers={}, inks={}, pins={}, tex=False, over=False):
        """code returns rgb, and in w how much it covers"""
        path = f'{to}/{name}'
        if lib.does_asset_exist(path): lib.delete_asset(path)
        m = tools.create_asset(name, to, u.Material, u.MaterialFactoryNew()); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', True); m.set_editor_property('blend_mode', blend)
        if over: m.set_editor_property('disable_depth_test', True)
        new = lambda k, y: mel.create_material_expression(m, k, -800, y); c = mel.create_material_expression(m, u.MaterialExpressionCustom, -300, 0); c.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT4); wires = [('UV', new(u.MaterialExpressionTextureCoordinate, 0), ''), ('T', new(u.MaterialExpressionTime, 80), '')]
        for n, v in numbers.items(): e = new(u.MaterialExpressionScalarParameter, 100); e.set_editor_property('parameter_name', n); e.set_editor_property('default_value', v); wires.append((n, e, ''))
        for n, v in inks.items(): e = new(u.MaterialExpressionVectorParameter, 200); e.set_editor_property('parameter_name', n); e.set_editor_property('default_value', u.LinearColor(*v)); wires.append((n, e, ''))
        for n, k in pins.items():
            e = new(k, 300)
            if n == 'Rel': e.set_editor_property('world_position_shader_offset', u.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
            wires.append((n, e, ''))
        if tex: e = new(u.MaterialExpressionTextureObjectParameter, 400); e.set_editor_property('parameter_name', 'Tex'); e.set_editor_property('texture', u.load_asset('/Engine/EngineResources/WhiteSquareTexture')); e.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_COLOR); wires.append(('Tex', e, ''))
        ins = []
        for n, *_ in wires: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        c.set_editor_property('inputs', ins); c.set_editor_property('code', noise + code)
        for n, e, out in wires:
            if not mel.connect_material_expressions(e, out, c, n): u.log_error(f'REMASTER {name}: {n} is not joined')
        rgb, a = (mel.create_material_expression(m, u.MaterialExpressionComponentMask, -100, y) for y in (0, 120))
        for e, on in ((rgb, 'rgb'), (a, 'a')): [e.set_editor_property(k, k in on) for k in 'rgba']; mel.connect_material_expressions(c, '', e, '')
        mel.connect_material_property(rgb, '', P.MP_EMISSIVE_COLOR)
        if blend == B.BLEND_TRANSLUCENT: mel.connect_material_property(a, '', P.MP_OPACITY)
        mel.recompile_material(m); return m
    # the storm turns round what stands before it, in few tones and big dots; Flash: lightning, Seed: which way it strikes, Heart: the light in its middle
    storm = '''float2 p = (floor(UV * float2(760, 184)) + 0.5) / float2(760, 184); float2 q = (p - float2(0.5, 0.60)) * float2(20, 4.8); float r = length(q * float2(0.62, 1.25)), a = 2.6 / (r + 0.55) + T * 0.035;
float2 s = float2(q.x * cos(a) - q.y * 1.7 * sin(a), q.x * sin(a) + q.y * 1.7 * cos(a)); float f = F.fbm(s * 1.15 + float2(0, T * 0.02)), g = F.fbm(s * 2.6 + f * 1.8 - T * 0.03); float v = saturate((f * 0.65 + g * 0.55 - 0.28) * 1.7);
float dots = F.h(p * 91.7) * 0.07; v = floor(saturate(v + dots) * 7) / 7;
float3 c = lerp(float3(0.006, 0.010, 0.024), float3(0.085, 0.125, 0.225), v); float heart = exp(-r * r * 1.5);
c += heart * Heart * lerp(float3(0.01, 0.10, 0.16), float3(0.16, 0.55, 0.72), v) * (0.85 + 0.15 * sin(T * 1.7));
float low = saturate(1 - abs(p.y - 0.80) / 0.17); c += low * low * float3(0.075, 0.095, 0.12) * (0.6 + 0.6 * v);
float x = Seed + (F.n(float2(p.y * 14, Seed * 9)) - 0.5) * 0.050 + (F.n(float2(p.y * 55, Seed * 5)) - 0.5) * 0.014, bolt = step(abs(p.x - x), 0.0011) * step(p.y, 0.79) + 0.35 * smoothstep(0.012, 0, abs(p.x - x)) * step(p.y, 0.80);
c += Flash * (float3(0.30, 0.38, 0.55) * (0.15 + v) * (0.35 + exp(-abs(p.x - x) * 9)) + bolt * Strike * float3(3.2, 4.2, 6.0)); '''
    shader('M_Storm', storm + 'return float4(c * Light, 1);', B.BLEND_OPAQUE, dict(Flash=0, Seed=.4, Strike=0, Heart=1, Light=1))
    # The upside-down picture of what stands on the floor, drawn only where the floor is seen, and mostly where it lies in water. Eye: the camera
    where = '''float3 at = Rel * (Deep / Near); float3 p = Eye + at; if (abs(p.z) > 0.8) return 0; float2 w = p.xy / 100;
float pool = smoothstep(0.47, 0.56, F.fbm(w * float2(0.62, 0.95) + 3.7)); float seam = min(abs(frac(p.x / 206.25 + 0.5) - 0.5), 1); float wet = lerp(0.16, 0.80, pool); float wave = (F.n(float2(w.x * 5, w.y * 11 + T * 1.3)) - 0.5) + 0.5 * sin(w.y * 26 + T * 3.1 + w.x * 4); '''
    pins = dict(Rel=u.MaterialExpressionWorldPosition, Deep=u.MaterialExpressionSceneDepth, Near=u.MaterialExpressionPixelDepth)
    shader('M_Mirror', where + '''float2 uv = UV; uv.x += wave * lerp(0.020, 0.008, pool); uv.y = 1 - uv.y; if (Flip > 0.5) uv.x = 1 - uv.x; if (uv.x < 0 || uv.x > 1) return 0; uv.x = (Frame + uv.x) / Frames;
float4 c = Tex.SampleLevel(TexSampler, uv, 0); float up = 1 - uv.y; float fade = saturate(1.05 - up * Fade); if (Vein > 0) { c.rgb *= Power * smoothstep(Rise + 0.03, Rise - 0.03, up); }
return float4(c.rgb * Tint.rgb, c.a * wet * fade * Alpha * (Vein > 0 ? step(up, Rise) : 1));''', B.BLEND_TRANSLUCENT, dict(Frame=0, Frames=1, Flip=0, Vein=0, Power=1, Rise=1, Fade=.6, Alpha=.8), dict(Tint=(.34, .38, .46, 1), Eye=(0, 0, 100, 0)), pins, tex=True, over=True)
    # the sky in the pools: a sheet over the whole floor; rings where drops fall, and the wave that a roar sends over it (Wave: metres)
    shader('M_Pools', where + '''float2 cell = floor(w * 2.6), in_ = frac(w * 2.6) - 0.5; float k = F.h(cell + 3.1), t = frac(T * 0.9 + k), turn = floor(T * 0.9 + k); float2 off = float2(F.h(cell + turn * 1.7), F.h(cell * 1.3 + turn)) * 0.5 - 0.25; float d = length((in_ - off) * float2(1, 1));
float ring = smoothstep(0.035, 0.0, abs(d - t * 0.24)) * (1 - t) * step(0.45, F.h(cell + turn)); float far = saturate(-p.y / 2600 + 0.2);
float3 c = lerp(float3(0.030, 0.045, 0.080), float3(0.06, 0.14, 0.20), far) + Flash * float3(0.12, 0.15, 0.22) + ring * float3(0.16, 0.24, 0.32); float r = length(w - float2(0, -17)), hit = smoothstep(1.6, 0, abs(r - Wave)) * Power;
c += hit * float3(0.25, 0.95, 1.25) * (0.6 + wave); return float4(c, saturate(pool * 0.62 + ring * 0.5 + hit));''', B.BLEND_TRANSLUCENT, dict(Flash=0, Wave=0, Power=0), dict(Eye=(0, 0, 100, 0)), pins, over=True)
    # its ice: alight up to Rise, and a pulse that runs through it
    shader('M_Vein', '''float up = 1 - UV.y; float4 c = Tex.SampleLevel(TexSampler, float2((Frame + (Flip > 0.5 ? 1 - UV.x : UV.x)) / Frames, UV.y), 0); float beat = 0.72 + 0.42 * pow(0.5 + 0.5 * sin(up * 7 - T * 2.1), 3); float edge = smoothstep(0.10, 0, abs(up - Rise)) * step(Rise, 1.0);
return float4(c.rgb * c.a * step(up, Rise) * (beat + edge * 3) * Power, 1);''', B.BLEND_ADDITIVE, dict(Frame=0, Frames=1, Flip=0, Power=5, Rise=1), tex=True)
    # Kind 0: a soft light, 1: mist that drifts along the ground, 2: beams out of the middle
    shader('M_Haze', '''float2 q = UV - 0.5; float r = length(q) * 2, v; if (Kind < 0.5) v = pow(saturate(1 - r), 2.2); else if (Kind < 1.5) { v = F.fbm(float2(UV.x * 7 + T * 0.05 + Seed, UV.y * 2.2 - T * 0.02)); v = smoothstep(0.38, 0.85, v) * sin(UV.y * 3.14159) * sin(UV.x * 3.14159); }
else { float a = atan2(q.y, q.x); v = pow(0.5 + 0.5 * sin(a * 9 + T * 0.21 + 1.8 * sin(a * 4 - T * 0.13)), 5) * (0.55 + 0.45 * sin(a * 5 - T * 0.17)) * pow(saturate(1 - r), 1.3) * smoothstep(0.02, 0.2, r); }
return float4(Ink.rgb * v * Power, 1);''', B.BLEND_ADDITIVE, dict(Kind=0, Power=1, Seed=0), dict(Ink=(.2, .7, 1, 1)))
    lib.save_directory(to, only_if_is_dirty=False, recursive=True); u.log('REMASTER title: 5 materials')
title()

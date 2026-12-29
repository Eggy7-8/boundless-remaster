"""Read and render Nitro audio directly from the local ROM."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from functools import cache
from math import pi, sin, log10
from pathlib import Path
import struct
import sys
import time
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
ROM = ROOT.parent / "Boundless Deluxe/roms/Boundless Black 2 v1.1.0.nds"
OUTPUT = ROOT / "extracted/sound"
RATE = 32728
CLOCK = 16756991
CONTROL_PERIOD = 64 * 2728 / (2 * CLOCK)
STEP_SAMPLES = RATE * CONTROL_PERIOD
MAX_TICKS = 200_000

# Reuse the project's read-only ROM reader without writing an import cache.
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "convert"))
from nds import Rom


def u16(data, at):
    return struct.unpack_from("<H", data, at)[0]


def u32(data, at):
    return struct.unpack_from("<I", data, at)[0]


def bounds(value, low, high):
    return max(low, min(value, high))


def signed(value, bits):
    return ((value + (1 << (bits - 1))) % (1 << bits)) - (1 << (bits - 1))


@dataclass(frozen=True)
class Entry:
    number: int
    name: str
    file_id: int
    bank: int = 0
    volume: int = 127
    waves: tuple[int, ...] = ()
    player: int = 0


class Archive:
    kinds = ("sequences", "sequence archives", "banks", "wave archives",
             "players", "groups", "stream players", "streams")
    file_tags = {0: b"SSEQ", 1: b"SSAR", 2: b"SBNK", 3: b"SWAR", 7: b"STRM"}

    @classmethod
    def from_rom(cls, path):
        rom = Rom(path)
        try:
            candidates = [name for name in rom.paths if name.lower().endswith(".sdat")]
            if not candidates:
                for name, file_id in rom.paths.items():
                    start = u32(rom.d, rom.fat + file_id * 8)
                    if rom.d[start:start + 4] == b"SDAT":
                        candidates.append(name)
            if len(candidates) != 1:
                raise ValueError(f"expected one SDAT, found {candidates}")
            return cls(rom.file(candidates[0]))
        finally:
            rom.d.close()
            rom.f.close()

    def __init__(self, data):
        if data[:4] != b"SDAT":
            raise ValueError("invalid SDAT header")
        self.data = data
        symb, _, info, info_size, fat, fat_size = struct.unpack_from("<6I", data, 16)
        if data[info:info + 4] != b"INFO" or data[fat:fat + 4] != b"FAT ":
            raise ValueError("missing SDAT INFO or FAT block")
        file_count = u32(data, fat + 8)
        if 12 + 16 * file_count > fat_size:
            raise ValueError("truncated SDAT FAT")
        self.fat = [struct.unpack_from("<II", data, fat + 12 + i * 16)
                    for i in range(file_count)]
        self.names = [[] for _ in self.kinds]
        self.subnames = {}
        if symb:
            if data[symb:symb + 4] != b"SYMB":
                raise ValueError("invalid SDAT SYMB block")
            for kind, relative in enumerate(struct.unpack_from("<8I", data, symb + 8)):
                if not relative:
                    continue
                table = symb + relative
                for i in range(u32(data, table)):
                    stride = 8 if kind == 1 else 4
                    at = table + 4 + stride * i
                    pointer = u32(data, at)
                    if kind == 1:
                        subtable = u32(data, at + 4)
                        if subtable:
                            at = symb + subtable
                            self.subnames[i] = [
                                self.string(symb, u32(data, at + 4 + 4 * j))
                                for j in range(u32(data, at))
                            ]
                    self.names[kind].append(self.string(symb, pointer))

        offsets = struct.unpack_from("<8I", data, info + 8)
        self.entries = [{} for _ in self.kinds]
        self.players = {}
        for kind, relative in enumerate(offsets):
            if not relative:
                continue
            later = [offset for offset in offsets if offset > relative]
            end = min(later, default=info_size)
            for number, at in self.info_records(info, relative, end, kind):
                if kind == 4:
                    self.players[number] = u16(data, at + 2)
                if kind not in self.file_tags:
                    continue
                file_id = u16(data, at)
                if file_id == 0xFFFF:
                    continue
                if file_id >= len(self.fat):
                    raise ValueError(f"{self.kinds[kind]} {number}: bad file ID {file_id}")
                start, size = self.fat[file_id]
                if size < 16 or start + size > len(data) or data[start:start + 4] != self.file_tags[kind]:
                    raise ValueError(f"{self.kinds[kind]} {number}: invalid {self.file_tags[kind].decode()} file")
                names = self.names[kind]
                name = names[number] if number < len(names) else ""
                fields = {}
                if kind == 0:
                    bank, volume, _, _, player = struct.unpack_from("<H4B", data, at + 4)
                    fields.update(bank=bank, volume=volume, player=player)
                elif kind == 2:
                    fields["waves"] = struct.unpack_from("<4H", data, at + 4)
                elif kind == 7:
                    fields["volume"] = data[at + 4]
                self.entries[kind][number] = Entry(number, name, file_id, **fields)
        self.sequences, self.sequence_archives, self.banks, self.wave_archives = self.entries[:4]
        self.streams = self.entries[7]

    def string(self, base, pointer):
        if not pointer:
            return ""
        start = base + pointer
        return self.data[start:self.data.index(0, start)].decode("ascii", errors="replace")

    def info_records(self, base, start, end, kind):
        at = base + start
        count = u32(self.data, at)
        if not count:
            return
        # This ROM's FAT LZ variant compacts the three large INFO tables:
        # a present prefix, a gap of absent slots, then a present suffix.
        size = {0: 12, 2: 12, 3: 4}.get(kind)
        if size:
            prefix, gap = struct.unpack_from("<HH", self.data, at + 4)
            if prefix + gap <= count and gap and end - start == 8 + (count - gap) * size:
                for index in range(count - gap):
                    number = index if index < prefix else index + gap
                    yield number, at + 8 + index * size
                return
        table_end = start + 4 + 4 * count
        if table_end > end:
            raise ValueError(f"invalid {self.kinds[kind]} INFO table")
        for number in range(count):
            pointer = u32(self.data, at + 4 + number * 4)
            if pointer:
                if pointer < table_end or pointer >= u32(self.data, base + 4):
                    raise ValueError(f"invalid {self.kinds[kind]} INFO pointer")
                yield number, base + pointer

    def file(self, entry):
        start, size = self.fat[entry.file_id]
        return memoryview(self.data)[start:start + size]

    @cache
    def sound_bank(self, number):
        data = self.file(self.banks[number])
        instruments = []
        for program in range(u32(data, 56)):
            at = 60 + program * 4
            kind = data[at]
            offset = u16(data, at + 1)
            if kind == 0:
                notes = ()
            elif kind < 16:
                notes = ((127, Instrument.read(data, offset, kind)),)
            elif kind == 16:
                first, last = data[offset:offset + 2]
                notes = tuple((key, read_region(data, offset + 2 + 12 * (key - first)))
                              for key in range(first, last + 1))
            elif kind == 17:
                notes = []
                for region, last in enumerate(data[offset:offset + 8]):
                    if last == 0:
                        break
                    notes.append((last, read_region(data, offset + 8 + 12 * region)))
                notes = tuple(notes)
            else:
                raise ValueError(f"bank {number}, program {program}: instrument type {kind}")
            instruments.append((kind, notes))
        return instruments

    @cache
    def sample(self, archive_number, index):
        data = self.file(self.wave_archives[archive_number])
        if not 0 <= index < u32(data, 56):
            raise ValueError(f"wave {archive_number}/{index} is absent")
        return read_wave(data, u32(data, 60 + index * 4))

    def cry(self, number):
        # BW2's cry routine uses the species number as the base wave archive ID.
        if not 1 <= number <= 649:
            raise ValueError("use a National Pokédex number from 1 to 649")
        return self.sample(number, 0)

    def commands(self, entry):
        data = self.file(entry)
        return Commands(data[u32(data, 24):])

    def archived_sequences(self):
        for archive in self.sequence_archives.values():
            data = self.file(archive)
            commands = Commands(data[u32(data, 24):])
            names = self.subnames.get(archive.number, [])
            for number in range(u32(data, 28)):
                offset, bank, volume, _, _, player = struct.unpack_from("<iH4B", data, 32 + number * 12)
                if offset >= 0:
                    name = names[number] if number < len(names) else ""
                    entry = Entry(number, name, archive.file_id, bank, volume, player=player)
                    yield f"{archive.number}:{number}", entry, commands, offset


@dataclass(frozen=True)
class Instrument:
    kind: int
    wave: int
    archive_slot: int
    root: int
    attack: int
    decay: int
    sustain: int
    release: int
    pan: int

    @classmethod
    def read(cls, data, offset, kind):
        return cls(kind, *struct.unpack_from("<HH6B", data, offset))


def read_region(data, offset):
    return Instrument.read(data, offset + 2, u16(data, offset))


@dataclass(frozen=True)
class Sample:
    pcm: np.ndarray
    rate: int
    loop: int | None = None    # The exclusive loop end is len(pcm).


IMA_STEPS = (
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34,
    37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
    157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494,
    544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552,
    1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428,
    4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487,
    12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086,
    29794, 32767,
)
IMA_INDEX = (-1, -1, -1, -1, 2, 4, 6, 8)
IMA_DELTAS = tuple(tuple(((2 * n + 1) * step) >> 3 for n in range(8)) for step in IMA_STEPS)


def decode_pcm(kind, data):
    if kind == 0:
        return np.frombuffer(data, dtype=np.int8).astype(np.int16) << 8
    if kind == 1:
        return np.frombuffer(data, dtype="<i2")
    if kind != 2:
        raise ValueError(f"unknown sample encoding {kind}")
    predictor, index = struct.unpack_from("<hB", data)
    index = min(88, index & 127)
    result = np.empty(2 * (len(data) - 4), dtype=np.int16)
    position = 0
    for octet in data[4:]:
        for code in (octet & 15, octet >> 4):
            delta = IMA_DELTAS[index][code & 7]
            predictor = bounds(predictor + (-delta if code & 8 else delta), -32767, 32767)
            index = bounds(index + IMA_INDEX[code & 7], 0, 88)
            result[position] = predictor
            position += 1
    return result


def read_wave(data, offset=0):
    if bytes(data[:4]) == b"SWAV":
        offset = u16(data, 12) + 8
    kind, looping, rate, _, start, tail = struct.unpack_from("<BBHHHI", data, offset)
    begin = offset + 12
    end = begin + 4 * (start + tail)
    if end > len(data) or not rate:
        raise ValueError("invalid SWAV size or rate")
    pcm = decode_pcm(kind, data[begin:end])
    loop = (4 * start, 2 * start, 8 * (start - 1))[kind] if looping else None
    if loop is not None and not 0 <= loop < len(pcm):
        raise ValueError("invalid SWAV loop")
    return Sample(pcm, rate, loop)


class Stream:
    def __init__(self, data):
        self.data = data
        at = u16(data, 12) + 8
        self.kind, loop, self.channels, _, self.rate, _ = struct.unpack_from("<4B2H", data, at)
        (start, self.frames, self.offset, self.blocks, self.block_size, self.block_frames,
         self.last_size, self.last_frames) = struct.unpack_from("<8I", data, at + 8)
        self.loop = start if loop else None

    def decode(self):
        pcm = np.empty((self.frames, self.channels), dtype=np.int16)
        offset = self.offset
        frame = 0
        for block in range(self.blocks):
            last = block == self.blocks - 1
            size = self.last_size if last else self.block_size
            count = self.last_frames if last else self.block_frames
            for channel in range(self.channels):
                encoded = self.data[offset:offset + size]
                pcm[frame:frame + count, channel] = decode_pcm(self.kind, encoded)[:count]
                offset += size
            frame += count
        if frame != self.frames:
            raise ValueError(f"STRM frame count mismatch ({frame} vs {self.frames})")
        return pcm


# Bytecode decoding is shared by the static checker and the sequencer.
# V is a big-endian base-128 integer, A is a little-endian 24-bit address.
COMMANDS = {0x80: "V", 0x81: "V", 0x93: "bA", 0x94: "A", 0x95: "A",
            **dict.fromkeys(range(0xB0, 0xB7), "bs"),
            **dict.fromkeys(range(0xB8, 0xBE), "bs"),
            **dict.fromkeys(range(0xC0, 0xD7), "b"),
            0xE0: "h", 0xE1: "h", 0xE3: "s",
            0xFC: "", 0xFD: "", 0xFE: "h", 0xFF: ""}
ARGUMENT_SIZE = {"b": 1, "h": 2, "s": 2, "A": 3}


class Commands:
    def __init__(self, data):
        self.data = data
        self.parsed = {}

    def read(self, offset, replace=False, depth=0):
        key = offset, replace
        if key in self.parsed:
            return self.parsed[key]
        if depth >= 8 or not 0 <= offset < len(self.data):
            raise ValueError(f"bad command offset 0x{offset:x}")
        op = self.data[offset]
        at = offset + 1
        if op in (0xA0, 0xA1, 0xA2):
            if replace:
                raise ValueError(f"nested argument replacement at 0x{offset:x}")
            nested, args, at = self.read(at, op != 0xA2, depth + 1)
            tail = {0xA0: "ss", 0xA1: "b", 0xA2: ""}[op]
            prefix = (nested, args)
        else:
            tail = "bV" if op < 0x80 else COMMANDS.get(op)
            if tail is None:
                raise ValueError(f"unknown command 0x{op:02x} at 0x{offset:x}")
            if replace and (not tail or tail[-1] == "A"):
                raise ValueError(f"invalid argument replacement at 0x{offset:x}")
            if replace:
                tail = tail[:-1]
            prefix = ()
        args = list(prefix)
        for kind in tail:
            if kind == "V":
                value = 0
                for _ in range(5):
                    if at >= len(self.data):
                        raise ValueError(f"truncated command at 0x{offset:x}")
                    octet = self.data[at]
                    at += 1
                    value = (value << 7) | (octet & 127)
                    if not octet & 128:
                        break
                else:
                    raise ValueError(f"oversized variable-length argument at 0x{offset:x}")
            else:
                end = at + ARGUMENT_SIZE[kind]
                if end > len(self.data):
                    raise ValueError(f"truncated command at 0x{offset:x}")
                value = int.from_bytes(self.data[at:end], "little", signed=kind == "s")
                at = end
            args.append(value)
        result = op, tuple(args), at
        self.parsed[key] = result
        return result

    def validate(self, offset=0):
        """Walk both sides of branches, all opened tracks and called subroutines."""
        work = [offset]
        visited = set()
        while work:
            at = work.pop()
            if at in visited:
                continue
            visited.add(at)
            op, args, following = self.read(at)
            while op == 0xA2:
                work.append(following)
                op, args = args
            if op in (0x93, 0x94, 0x95):
                work.append(args[-1])
            if op not in (0x94, 0xFD, 0xFF):
                work.append(following)
        return len(visited)

ATTACK_TAIL = (0, 1, 5, 14, 26, 38, 51, 63, 73, 84, 92, 100, 109, 116, 123, 127, 132, 137, 143)
ATTACK = tuple(255 - n if n < 109 else ATTACK_TAIL[127 - n] for n in range(128))
FALL = tuple(2 * n + 1 if n < 50 else 7680 // (126 - n) for n in range(126)) + (15360, 65535)
SUSTAIN = (-32768,) + tuple(max(n - 723, round(400 * log10(n / 127))) for n in range(1, 128))
FLOOR = -723 * 128


def hardware_gain(attenuation):
    divider = 16 if attenuation < -240 else 4 if attenuation < -120 else 2 if attenuation < -60 else 1
    # The three upper endpoints below full scale remain at 126.
    ceiling = 126 if attenuation in (-121, -61, -1) else 127
    multiplier = min(ceiling, round(128 * divider * 10 ** (attenuation / 200)))
    return (128 if multiplier == 127 else multiplier) / (128 * divider)


VOLUME = tuple(hardware_gain(n) for n in range(-723, 1))
CONTROL_DEFAULTS = {
    0xC0: 64, 0xC1: 127, 0xC3: 0, 0xC4: 0, 0xC5: 2, 0xC6: 64, 0xC7: 1,
    0xC8: 0, 0xCA: 0, 0xCB: 16, 0xCC: 0, 0xCD: 1, 0xCE: 0, 0xCF: 0,
    0xD5: 127, 0xE0: 0, 0xE3: 0,
}


@dataclass
class Track:
    pc: int
    ready: int = 0
    program: int = 0
    portamento_key: int = 60
    condition: bool = True
    stack: list = field(default_factory=list)
    controls: dict = field(default_factory=lambda: CONTROL_DEFAULTS.copy())
    visits: dict = field(default_factory=dict)
    boundary: tuple[int, int, int] | None = None
    back_edges: dict = field(default_factory=dict)
    await_sample: bool = False


@dataclass(frozen=True)
class Timing:
    end: int
    loop: tuple[int, int] | None
    stop_tick: int | None
    start_tick: int | None = None


class SampleTimingRequired(ValueError):
    pass


class SustainedSequence(ValueError):
    pass


class Sequencer:
    def __init__(self, commands, start=0, mixer=None):
        self.commands = commands
        self.mixer = mixer
        self.tracks = {0: Track(start)}
        self.track_mask = 0xFFFF
        self.tick = 0
        self.cycle = 0
        self.frame = 0
        self.tempo = 120
        self.master = 127
        self.variables = [-1] * 32
        self.random_state = 0
        self.randomized = False
        self.dynamic_flow = False

    def random_int(self, low, high):
        self.randomized = True
        self.random_state = (0x19660D * self.random_state + 0x3C6EF35F) & 0xFFFFFFFF
        return low + (((self.random_state >> 16) * (high - low + 1)) >> 16)

    def variable_command(self, track, op, number, value):
        original = self.variables[number]
        if op >= 0xB8:
            checks = (original == value, original >= value, original > value,
                      original <= value, original < value, original != value)
            track.condition = checks[op - 0xB8]
            return
        if op == 0xB0:
            updated = value
        elif op == 0xB1:
            updated = original + value
        elif op == 0xB2:
            updated = original - value
        elif op == 0xB3:
            updated = original * value
        elif op == 0xB4:
            updated = int(original / value) if value else original
        elif op == 0xB5:
            updated = original << min(value, 16) if value >= 0 else original >> min(-value, 16)
        else:
            magnitude = self.random_int(0, abs(value))
            updated = -magnitude if value < 0 else magnitude
        self.variables[number] = signed(updated, 16)

    def step_track(self, number, track):
        for _ in range(10_000):
            address = track.pc
            track.visits.setdefault((address, tuple(track.stack)), (self.tick, self.frame))
            op, args, track.pc = self.commands.read(address)
            while op in (0xA0, 0xA1, 0xA2):
                if op == 0xA2:
                    self.dynamic_flow = True
                    if not track.condition:
                        break
                    op, args = args
                elif op == 0xA0:
                    nested, parameters, a, b = args
                    op, args = nested, (*parameters, self.random_int(min(a, b), max(a, b)))
                else:
                    nested, parameters, index = args
                    op, args = nested, (*parameters, self.variables[index])
            if op == 0xA2:
                continue
            if op < 0x80:
                velocity, length = args
                length = max(0, length)
                key = bounds(op + signed(track.controls[0xC3], 8), 0, 127)
                if self.mixer is not None:
                    self.mixer.note(self, track, key, velocity, length)
                track.portamento_key = key
                if track.controls[0xC7]:
                    if length:
                        track.ready = self.tick + length
                        return
                    if self.mixer is None:
                        raise SampleTimingRequired("a track waits for a zero-length note to finish")
                    if self.mixer.has_voice(track):
                        track.await_sample = True
                        return
            elif op == 0x80:
                if args[0] > 0:
                    track.ready = self.tick + args[0]
                    return
            elif op == 0x81:
                track.program = max(0, args[0])
            elif op == 0x93:
                index, target = args
                if index != number and index < 16 and self.track_mask & (1 << index):
                    if self.mixer is not None and index in self.tracks:
                        self.mixer.release_track(self.tracks[index])
                    self.tracks[index] = Track(target, self.tick)
            elif op == 0x94:
                track.pc = args[0]
                if track.pc < address:
                    self.mark_boundary(track)
            elif op == 0x95:
                if len(track.stack) < 3:
                    track.stack.append((track.pc, -1))
                    track.pc = args[0]
            elif 0xB0 <= op <= 0xBD:
                self.variable_command(track, op, *args)
            elif op == 0xC2:
                self.master = bounds(args[0], 0, 127)
            elif op == 0xC9:
                track.portamento_key = bounds(args[0] + signed(track.controls[0xC3], 8), 0, 127)
                track.controls[0xCE] = 1
            elif op == 0xD4:
                if len(track.stack) < 3:
                    track.stack.append((track.pc, args[0]))
            elif op == 0xD6:
                pass   # A debugger command with no audio effect.
            elif op == 0xE1:
                self.tempo = bounds(args[0], 1, 65535)
            elif op == 0xFC:
                if track.stack and track.stack[-1][1] >= 0:
                    target, remaining = track.stack[-1]
                    if remaining == 1:
                        track.stack.pop()
                    else:
                        track.pc = target
                        track.stack[-1] = target, max(0, remaining - 1)
                        if not remaining:
                            self.mark_boundary(track)
            elif op == 0xFD:
                if track.stack and track.stack[-1][1] == -1:
                    track.pc, _ = track.stack.pop()
            elif op == 0xFE:
                self.track_mask = args[0] | 1
            elif op == 0xFF:
                del self.tracks[number]
                if self.mixer is not None:
                    self.mixer.release_track(track)
                return
            else:
                if op == 0xC8 and self.mixer is not None:
                    self.mixer.release_track(track)
                track.controls[op] = args[0]
        raise ValueError(f"track {number} did not advance at tick {self.tick}")

    def mark_boundary(self, track):
        if not self.dynamic_flow:
            visit = track.visits.get((track.pc, tuple(track.stack)))
            if visit is not None and visit[1] < self.frame:
                track.boundary = (*visit, self.tick)
                pc = track.pc
                track.back_edges[pc] = track.back_edges.get(pc, 0) + 1

    def explicit_loop(self):
        # Most BW2 songs have a backward branch on each active track at
        # the same tick, to addresses first reached at the same earlier tick.
        boundaries = {track.boundary for track in self.tracks.values()}
        if self.dynamic_flow or len(boundaries) != 1 or None in boundaries:
            return None
        start_tick, start_frame, end_tick = boundaries.pop()
        if end_tick == self.tick - 1:
            return Timing(self.frame, (start_frame, self.frame), end_tick, start_tick)
        return None

    def random_passes_finished(self, passes):
        return self.randomized and bool(self.tracks) and all(
            max(track.back_edges.values(), default=0) >= passes
            for track in self.tracks.values()
        )

    def step_tick(self):
        if self.mixer is not None:
            self.mixer.expire(self.tick)
        for number in range(16):
            track = self.tracks.get(number)
            if track is None or track.ready > self.tick:
                continue
            if track.await_sample:
                if self.mixer.has_voice(track):
                    continue
                track.await_sample = False
            self.step_track(number, track)
        self.tick += 1

    def loop_state(self):
        # Keep the full control-flow state. Envelope and oscillator phases
        # can continue across a musical loop, so they are excluded.
        tracks = tuple((number, track.pc, max(0, track.ready - self.tick),
                        track.program, track.condition, track.await_sample, tuple(track.stack),
                        tuple(sorted(track.controls.items())))
                       for number, track in sorted(self.tracks.items()))
        return tracks, self.track_mask, self.tempo, self.master, tuple(self.variables)

    def run(self, passes=1, frame_limit=None):
        """Advance the Nitro control clock, with 48 sequence ticks per beat."""
        seen = {}
        stop_tick = None
        loop_times = None
        tick_credit = 240
        while self.tracks and self.tick < MAX_TICKS and self.cycle < 600_000:
            if frame_limit is not None and self.frame >= frame_limit:
                return Timing(self.frame, loop_times, stop_tick)
            while tick_credit >= 240 and self.tracks and self.tick < MAX_TICKS:
                if self.tick == stop_tick:
                    return Timing(self.frame, loop_times, stop_tick)
                candidate = None
                detect = (stop_tick is None and not self.randomized
                          and not any(track.await_sample for track in self.tracks.values())
                          and any(track.ready <= self.tick for track in self.tracks.values()))
                if detect:
                    state = self.loop_state()
                    previous = seen.get(state)
                    if previous is not None:
                        old_tick, old_frame = previous
                        if old_frame < self.frame:
                            candidate = Timing(self.frame, (old_frame, self.frame), self.tick, old_tick)
                    else:
                        seen[state] = self.tick, self.frame
                if candidate is None:
                    tick_credit -= 240
                    self.step_tick()
                    if frame_limit is None and self.mixer is not None and self.tracks and all(
                        track.await_sample and self.mixer.has_indefinite_voice(track)
                        for track in self.tracks.values()
                    ):
                        raise SustainedSequence("the game stops this sustained cue externally. Use --seconds")
                    if self.random_passes_finished(passes):
                        return Timing(self.frame, None, self.tick - 1)
                    if stop_tick is None and not self.randomized:
                        candidate = self.explicit_loop()
                if candidate is not None:
                    loop_times = candidate.loop
                    if passes == 1:
                        return candidate
                    period = candidate.stop_tick - candidate.start_tick
                    stop_tick = candidate.stop_tick + period * (passes - 1)
            if not self.tracks:
                break
            if self.mixer is None:
                cycles = (240 - tick_credit + self.tempo - 1) // self.tempo
                tick_credit += cycles * self.tempo
                self.cycle += cycles
                self.frame = round(self.cycle * STEP_SAMPLES)
            else:
                tick_credit += self.tempo
                self.render_cycle(frame_limit)
        if self.tracks:
            raise ValueError("sequence exceeded the playback limit without a stable loop")
        # Finish release tails, with an upper bound for very slow envelopes.
        if self.mixer is not None:
            for _ in range(round(2 / CONTROL_PERIOD)):
                if not any(self.mixer.voices) or (frame_limit is not None and self.frame >= frame_limit):
                    break
                self.render_cycle(frame_limit)
        return Timing(self.frame, loop_times, stop_tick)

    def render_cycle(self, frame_limit=None):
        self.cycle += 1
        end = round(self.cycle * STEP_SAMPLES)
        if frame_limit is not None:
            end = min(end, frame_limit)
        if self.mixer is not None:
            self.mixer.mix(end - self.frame, self.master, self.tick)
        self.frame = end


def noise_period():
    data = np.empty(32767, dtype=np.int16)
    state = 0x7FFF
    for i in range(len(data)):
        bit = state & 1
        state = (state >> 1) ^ (0x6000 if bit else 0)
        data[i] = -32767 if bit else 32767
    return data


NOISE = noise_period()
PSG_ORDER = tuple(range(8, 14))
NOISE_ORDER = (14, 15)
PCM_ORDER = (4, 5, 6, 7, 2, 0, 3, 1, *PSG_ORDER, *NOISE_ORDER)
PHASE = np.arange(1 + int(STEP_SAMPLES), dtype=np.float64)


@dataclass
class Voice:
    track: Track
    instrument: Instrument
    sample: Sample | None
    key: int
    velocity: int
    end: int | None
    priority: int
    attack: int
    decay: int
    sustain: int
    release: int
    position: float = 0.0
    envelope: int = FLOOR
    stage: int = 0
    age: int = 0
    sweep: int = 0
    sweep_length: int = 0
    sweep_start: int = 0
    manual_sweep: bool = False

    def start_sweep(self, tick, length):
        controls = self.track.controls
        self.sweep = controls[0xE3]
        self.sweep_length = 0
        self.sweep_start = tick
        self.manual_sweep = not controls[0xCF]
        if controls[0xCE]:
            self.sweep += 64 * (self.track.portamento_key - self.key)
            self.sweep_length = length if self.manual_sweep else abs(self.sweep) * controls[0xCF] ** 2 >> 11

    def key_off(self):
        self.stage = 3
        self.priority = 1

    def advance_envelope(self):
        if self.stage == 0:
            previous = self.envelope >> 7
            while self.envelope >> 7 == previous and self.envelope:
                self.envelope = -((-self.envelope * self.attack) >> 8)
            if not self.envelope:
                self.stage = 1
        elif self.stage == 1:
            self.envelope = max(self.sustain, self.envelope - self.decay)
            if self.envelope == self.sustain:
                self.stage = 2
        elif self.stage == 3:
            self.envelope -= self.release
        return self.envelope > FLOOR

    def signal(self, size, tick, emit):
        controls = self.track.controls
        tuning = self.key - self.instrument.root + signed(controls[0xC4], 8) * controls[0xC5] / 128
        pan = self.instrument.pan + controls[0xC0] - 64
        gain = 0
        if self.sweep_length:
            elapsed = tick - self.sweep_start if self.manual_sweep else self.age
            tuning += self.sweep / 64 * max(0, 1 - elapsed / self.sweep_length)
        if controls[0xCA] and self.age >= controls[0xE0]:
            phase = (self.age - controls[0xE0]) * controls[0xCB] / 512
            modulation = sin(2 * pi * phase) * controls[0xCA] * controls[0xCD] / 128
            if controls[0xCC] == 0:
                tuning += modulation
            elif controls[0xCC] == 1:
                gain = round(60 * modulation)
            elif controls[0xCC] == 2:
                pan += round(64 * modulation)
        self.age += 1
        if self.sample is not None:
            base = self.sample.rate
        else:
            # PSG hardware clocks eight positions per pulse period. Its
            # pitch reference is MIDI 69 even when a bank uses another root.
            base = 3520
            tuning += self.instrument.root - 69
        speed = base * 2 ** (tuning / 12) / RATE
        start = self.position
        self.position += size * speed
        if not emit:
            finished = (self.sample is not None and self.sample.loop is None
                        and self.position >= len(self.sample.pcm))
            return None, pan, gain, finished
        positions = start + PHASE[:size] * speed
        if self.sample is None:
            indexes = positions.astype(np.int64)
            if self.instrument.kind == 2:
                high = (indexes & 7) >= (7 - (self.instrument.wave & 7))
                values = np.where(high, 32767, -32767)
            else:
                values = NOISE[indexes % len(NOISE)]
            return values, pan, gain, False

        pcm, loop = self.sample.pcm, self.sample.loop
        if loop is None:
            count = min(size, int(np.searchsorted(positions, len(pcm))))
            positions = positions[:count]
        else:
            span = len(pcm) - loop
            positions = np.where(positions >= len(pcm), loop + (positions - loop) % span, positions)
            if self.position >= len(pcm):
                self.position = loop + (self.position - loop) % span
        indexes = positions.astype(np.int64)
        next_indexes = np.minimum(indexes + 1, len(pcm) - 1)
        if loop is not None:
            next_indexes = np.where(indexes + 1 == len(pcm), loop, next_indexes)
        fraction = positions - indexes
        values = pcm[indexes] * (1 - fraction) + pcm[next_indexes] * fraction
        return values, pan, gain, loop is None and self.position >= len(pcm)


class Mixer:
    def __init__(self, archive, entry, emit=True):
        self.archive = archive
        self.bank = archive.banks[entry.bank]
        self.instruments = archive.sound_bank(entry.bank)
        self.mask = archive.players.get(entry.player, 0xFFFF) or 0xFFFF
        self.entry_volume = SUSTAIN[bounds(entry.volume, 0, 127)]
        self.voices = [None] * 16
        self.blocks = []
        self.emit = emit

    def has_voice(self, track):
        return any(voice is not None and voice.track is track for voice in self.voices)

    def has_indefinite_voice(self, track):
        return any(voice is not None and voice.track is track
                   and voice.stage != 3 and voice.end is None
                   and (voice.sample is None or voice.sample.loop is not None)
                   for voice in self.voices)

    def release_track(self, track):
        for voice in self.voices:
            if voice is not None and voice.track is track:
                voice.key_off()

    def expire(self, tick):
        for voice in self.voices:
            if voice is not None and voice.stage != 3 and voice.end is not None and voice.end <= tick:
                voice.key_off()

    def note(self, sequencer, track, key, velocity, length):
        controls = track.controls
        tied = bool(controls[0xC8])
        if tied:
            for voice in self.voices:
                if voice is not None and voice.track is track and voice.stage != 3:
                    voice.key = key
                    voice.velocity = SUSTAIN[bounds(velocity, 0, 127)]
                    voice.age = 0
                    voice.start_sweep(sequencer.tick, length)
                    return
        if not 0 <= track.program < len(self.instruments):
            return
        kind, regions = self.instruments[track.program]
        instrument = next((note for end, note in regions if key <= end and (kind != 16 or key == end)), None)
        if instrument is None or not instrument.kind:
            return
        if instrument.kind not in (1, 2, 3):
            raise ValueError(f"unsupported SBNK note type {instrument.kind} in bank {self.bank.number}")
        priority = controls[0xC6]
        order = (PCM_ORDER, PSG_ORDER, NOISE_ORDER)[instrument.kind - 1]
        eligible = [channel for channel in order if self.mask & (1 << channel)]
        if not eligible:
            return
        channel = min(eligible, key=lambda i: (-1, 0) if self.voices[i] is None else
                      (self.voices[i].priority, self.voices[i].envelope + self.voices[i].velocity * 128))
        current = self.voices[channel]
        if current is not None and current.priority > priority:
            return

        sample = None
        if instrument.kind == 1:
            sample = self.archive.sample(self.bank.waves[instrument.archive_slot], instrument.wave)
            if not len(sample.pcm):
                return
        envelope = [instrument.attack, instrument.decay, instrument.sustain, instrument.release]
        for i, default in enumerate(envelope):
            setting = controls.get(0xD0 + i, 0xFF)
            envelope[i] = bounds(default if setting == 0xFF else setting, 0, 127)
        attack, decay, sustain, release = envelope
        voice = Voice(track, instrument, sample, key, SUSTAIN[bounds(velocity, 0, 127)],
                      None if tied or length == 0 else sequencer.tick + length,
                      priority, ATTACK[attack], FALL[decay], max(FLOOR, SUSTAIN[sustain] * 128), FALL[release])
        voice.start_sweep(sequencer.tick, length)
        self.voices[channel] = voice

    def mix(self, size, master, tick):
        block = np.zeros((size, 2), dtype=np.float32) if self.emit else None
        for channel, voice in enumerate(self.voices):
            if voice is None:
                continue
            audible_envelope = voice.advance_envelope()
            if not audible_envelope and voice.stage == 3:
                self.voices[channel] = None
                continue
            values, pan, modulation, finished = voice.signal(size, tick, self.emit)
            if finished:
                self.voices[channel] = None
            if not audible_envelope or block is None:
                continue
            control = voice.track.controls
            attenuation = ((voice.envelope >> 7) + voice.velocity + modulation + self.entry_volume
                           + SUSTAIN[bounds(master, 0, 127)] + SUSTAIN[bounds(control[0xC1], 0, 127)]
                           + SUSTAIN[bounds(control[0xD5], 0, 127)])
            gain = VOLUME[bounds(attenuation, -723, 0) + 723]
            balance = 1 if pan >= 127 else max(0, pan) / 128
            block[:len(values), 0] += values * (gain * (1 - balance))
            block[:len(values), 1] += values * (gain * balance)
        if block is not None:
            self.blocks.append(block)


def render_sequence(archive, entry, commands, start=0, loops=1, frame_limit=None):
    mixer = Mixer(archive, entry)
    timing = Sequencer(commands, start, mixer).run(loops, frame_limit)
    pcm = np.concatenate(mixer.blocks) * 0.5 if mixer.blocks else np.zeros((1, 2), dtype=np.float32)
    peak = float(np.max(np.abs(pcm)))
    return pcm, timing.loop, peak

def output_path(argument):
    path = Path(argument)
    root = OUTPUT.resolve()
    if root != OUTPUT:
        raise ValueError("extracted/sound must be a real directory inside the project")
    candidate = path.resolve()
    if not path.is_absolute() and not candidate.is_relative_to(root):
        candidate = (root / path).resolve()
    if not candidate.is_relative_to(root) or candidate.suffix.lower() != ".wav":
        raise ValueError(f"choose a WAV path inside {OUTPUT}")
    return candidate


def write_wav(path, samples, rate, loop=None):
    channels = 1 if samples.ndim == 1 else samples.shape[1]
    pcm = np.rint(samples).clip(-32768, 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w+b") as file:
        with wave.open(file, "wb") as writer:
            writer.setparams((channels, 2, rate, len(pcm), "NONE", "not compressed"))
            writer.writeframes(pcm.tobytes())
        if loop:
            # RIFF smpl stores the last included sample. Our API reports an
            # exclusive end, like a Python slice.
            sample_loop = struct.pack("<15I", 0, 0, round(1e9 / rate), 60, 0, 0, 0, 1, 0,
                                      0, 0, loop[0], loop[1] - 1, 0, 0)
            file.write(b"smpl" + struct.pack("<I", len(sample_loop)) + sample_loop)
            size = file.tell()
            file.seek(4)
            file.write(struct.pack("<I", size - 8))


def all_sequences(archive):
    for entry in archive.sequences.values():
        yield str(entry.number), entry, archive.commands(entry), 0
    yield from archive.archived_sequences()


def resolve_sound(archive, query):
    label = query.casefold()
    number = int(query) if query.isdecimal() else None
    if label.startswith("stream:") or label.startswith("strm_"):
        key = label.removeprefix("stream:")
        for entry in archive.streams.values():
            if key == str(entry.number) or key == entry.name.casefold():
                return entry, None, 0
        raise ValueError(f"stream {query!r} was not found")
    if number is not None:
        entry = archive.sequences.get(number)
        if entry is not None:
            return entry, archive.commands(entry), 0
    if number is None:
        for entry in archive.sequences.values():
            if label == entry.name.casefold():
                return entry, archive.commands(entry), 0
        for id_text, entry, commands, start in archive.archived_sequences():
            if label in (id_text, entry.name.casefold()):
                return entry, commands, start
    raise ValueError(f"sequence {query!r} was not found")


def list_archive(archive):
    lengths = {}
    print("ID          Name                              Bytes    Length (intro + first loop or sequence end)")
    for label, entry, commands, start in all_sequences(archive):
        key = entry.file_id, start
        if key not in lengths:
            try:
                try:
                    timing = Sequencer(commands, start).run()
                except SampleTimingRequired:
                    timing = Sequencer(commands, start, Mixer(archive, entry, emit=False)).run()
                lengths[key] = f"{timing.end / RATE:8.3f} s" + ("  loop" if timing.loop else "")
            except SustainedSequence:
                lengths[key] = "sustained (no fixed length)"
            except (ValueError, IndexError) as error:
                lengths[key] = f"unknown ({error})"
        size = archive.fat[entry.file_id][1]
        print(f"{label:11} {entry.name or '(unnamed)':31} {size:9} {lengths[key]}")
    for kind in (1, 2, 3, 7):
        print(f"\n{archive.kinds[kind].capitalize()}")
        for entry in archive.entries[kind].values():
            size = archive.fat[entry.file_id][1]
            details = ""
            if kind == 7:
                stream = Stream(archive.file(entry))
                details = f" {stream.frames / stream.rate:8.3f} s" + ("  loop" if stream.loop is not None else "")
            print(f"{entry.number:11} {entry.name or '(unnamed)':31} {size:9}{details}")


def self_check(archive):
    np.testing.assert_array_equal(decode_pcm(0, b"\x80\xff\x00\x7f"),
                                  [-32768, -256, 0, 32512])
    np.testing.assert_array_equal(decode_pcm(1, struct.pack("<4h", -456, 0, 123, 32767)),
                                  [-456, 0, 123, 32767])
    np.testing.assert_array_equal(decode_pcm(2, struct.pack("<hBB", 1000, 0, 0) + b"\x71\x28"),
                                  [1002, 1015, 1013, 1021])
    np.testing.assert_array_equal(decode_pcm(2, struct.pack("<hBB", -32760, 88, 0) + b"\xff"),
                                  [-32767, -32767])
    swav = struct.pack("<BBHHHI", 2, 1, RATE, 0, 2, 1) + bytes(12)
    loop = read_wave(swav)
    assert (loop.loop, len(loop.pcm)) == (8, 16)
    swav = struct.pack("<BBHHHI", 1, 1, RATE, 0, 1, 1) + bytes(8)
    loop = read_wave(swav)
    assert (loop.loop, len(loop.pcm)) == (2, 4)
    print("PASS PCM8, PCM16, Nintendo IMA-ADPCM and SWAV loops", flush=True)

    failures = []
    checked = 0
    for label, entry, commands, start in all_sequences(archive):
        try:
            commands.validate(start)
        except (ValueError, IndexError, struct.error) as error:
            failures.append(f"{label} {entry.name}: {error}")
        checked += 1
    for error in failures:
        print(f"FAIL {error}", flush=True)
    print(f"{checked - len(failures)}/{checked} sequences parsed", flush=True)
    if failures:
        raise ValueError(f"{len(failures)} sequences failed bytecode validation")

    for number in (1104, 1128):
        entry = archive.sequences[number]
        started = time.perf_counter()
        pcm, loop, peak = render_sequence(archive, entry, archive.commands(entry))
        elapsed = time.perf_counter() - started
        assert loop is not None, f"{entry.name}: no loop"
        start, end = loop
        assert 0 < start < end == len(pcm) and RATE * 20 < end - start < RATE * 180, loop
        assert np.isfinite(pcm).all() and 32 < peak < 32767, peak
        assert np.any(pcm[start:end, 0] != pcm[start:end, 1]), "expected stereo mix"
        assert elapsed < 60, f"{entry.name}: took {elapsed:.1f}s"
        print(f"PASS {number} {entry.name} | loop [{start}, {end}) | "
              f"peak {peak:.0f}/32767 | {elapsed:.2f}s", flush=True)


def print_output(path, frames, rate, loop):
    print(f"{path} ({frames} frames at {rate} Hz)")
    if loop:
        print(f"Loop start {loop[0]}, end {loop[1]} (exclusive, in samples)")
    else:
        print("No loop")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM, help="read from this local Nintendo DS ROM")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list archive entries and playback lengths")
    render = sub.add_parser("render", help="convert a sequence or stream to WAV")
    render.add_argument("sequence", help="SSEQ number or name, SSAR number:index, or STRM name or stream:number")
    render.add_argument("output")
    render.add_argument("--loops", type=int, choices=range(1, 17), default=1,
                        metavar="1-16", help="number of complete passes through a loop (default: 1)")
    render.add_argument("--seconds", type=float, help="stop after this long, for sounds the game stops itself")
    cry = sub.add_parser("cry", help="convert a National Pokédex cry to WAV")
    cry.add_argument("number", type=int)
    cry.add_argument("output")
    sub.add_parser("check", help="validate all bytecode and render two tunes in memory")
    args = parser.parse_args(argv)
    seconds = getattr(args, "seconds", None)
    if seconds is not None and not 1 / RATE <= seconds <= 600:
        parser.error("--seconds must be between one sample and 600 seconds")
    try:
        path = output_path(args.output) if args.command in ("render", "cry") else None
        archive = Archive.from_rom(args.rom)
        if args.command == "list":
            list_archive(archive)
        elif args.command == "check":
            self_check(archive)
        elif args.command == "cry":
            sample = archive.cry(args.number)
            write_wav(path, sample.pcm, sample.rate)
            print_output(path, len(sample.pcm), sample.rate, None)
        else:
            entry, commands, start = resolve_sound(archive, args.sequence)
            if commands is None:
                stream = Stream(archive.file(entry))
                pcm = stream.decode()
                loop = None if stream.loop is None else (stream.loop, stream.frames)
                if loop and args.loops > 1:
                    pcm = np.concatenate([pcm] + [pcm[stream.loop:]] * (args.loops - 1))
                rate = stream.rate
                if seconds is not None:
                    pcm = pcm[:max(1, round(seconds * rate))]
                    if loop and loop[1] > len(pcm):
                        loop = None
            else:
                frame_limit = round(seconds * RATE) if seconds is not None else None
                pcm, loop, peak = render_sequence(archive, entry, commands, start, args.loops, frame_limit)
                if peak >= 32767:
                    # Preserve headroom when an archive's mix exceeds full scale.
                    pcm *= 32766 / peak
                    print("Reduced output gain to avoid clipping.", file=sys.stderr)
                rate = RATE
            write_wav(path, pcm, rate, loop)
            print_output(path, len(pcm), rate, loop)
    except (ValueError, KeyError, IndexError, OSError, struct.error, AssertionError) as error:
        parser.exit(1, f"sound.py: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Assembler, structured code generator and disc packer for the PTS1 accelerator."""
import argparse
from pathlib import Path
import re
import struct

SECTOR = 2048
OPCODES = {
    'halt': 0, 'ldi': 1, 'add': 2, 'sub': 3, 'and': 4, 'or': 5, 'xor': 6,
    'shl': 7, 'shr': 8, 'ld': 9, 'st': 10, 'jmp': 11, 'bnz': 12,
    'wait': 13, 'mul': 15,
}

class Assembler:
    def __init__(self):
        self.code = bytearray()
        self.labels = {}
        self.links = []

    def emit(self, opcode, *args):
        self.code.extend(bytes([opcode, *args]).ljust(4, b'\0'))

    def label(self, name):
        if name in self.labels:
            raise ValueError(f'Duplicate label {name}')
        self.labels[name] = len(self.code) // 4

    def immediate(self, reg, value):
        if not 0 <= value <= 0xffff:
            raise ValueError('Immediate must fit in 16 bits')
        self.emit(1, reg, value & 255, value >> 8)

    def literal(self, reg, value, scratch):
        value &= 0xffffffff
        if value <= 0xffff:
            self.immediate(reg, value)
            return
        if reg == scratch:
            raise ValueError('A 32-bit literal needs a separate scratch register')
        self.immediate(reg, value >> 16)
        self.immediate(scratch, 16)
        self.emit(7, reg, reg, scratch)
        self.immediate(scratch, value & 65535)
        self.emit(5, reg, reg, scratch)

    def branch(self, name, reg=None):
        self.links.append((len(self.code), name, reg))
        if reg is None:
            self.emit(11)
        else:
            self.emit(12, reg)

    def finish(self):
        output = bytearray(self.code)
        for offset, name, reg in self.links:
            if name not in self.labels:
                raise ValueError(f'Undefined label {name}')
            index = self.labels[name]
            if reg is None:
                output[offset+1:offset+4] = index.to_bytes(3, 'little')
            else:
                struct.pack_into('<H', output, offset+2, index)
        return bytes(output)

def assemble(source):
    assembler = Assembler()
    constants = {}

    def number(value):
        return constants[value] if value in constants else int(value, 0)

    def register(value):
        if not re.fullmatch(r'[rR](?:[0-9]|1[0-5])', value):
            raise ValueError(f'Invalid register {value}')
        return int(value[1:])

    for line_no, line in enumerate(source.splitlines(), 1):
        words = line.partition(';')[0].strip().replace(',', ' ').split()
        if not words:
            continue
        name, *args = words
        try:
            if name.endswith(':') and not args:
                assembler.label(name[:-1])
                continue
            if name == '.equ':
                key, value = args
                if key in constants:
                    raise ValueError(f'Duplicate constant {key}')
                constants[key] = number(value)
                continue
            if name == 'lit':
                dest, value, scratch = args
                assembler.literal(register(dest), number(value), register(scratch))
                continue
            opcode = OPCODES[name]
            if opcode in (0, 13) and not args:
                assembler.emit(opcode)
            elif opcode == 1:
                dest, immediate = args
                assembler.immediate(register(dest), number(immediate))
            elif opcode in (9, 10):
                dest, addr, offset = args
                delta = number(offset)
                if not -128 <= delta <= 127:
                    raise ValueError('Offset must fit in a signed byte')
                assembler.emit(opcode, register(dest), register(addr), delta & 255)
            elif opcode == 11:
                target, = args
                assembler.branch(target)
            elif opcode == 12:
                reg, target = args
                assembler.branch(target, register(reg))
            elif opcode in (*range(2, 9), 15) and len(args) == 3:
                assembler.emit(opcode, *(register(value) for value in args))
            else:
                raise ValueError(f'Invalid operands for {name}')
        except (KeyError, ValueError) as error:
            raise ValueError(f'Line {line_no}: {error}') from error
    return assembler.finish()

def pack_disc(title, disc_id, accelerator, supervisor, data=b'', pcm=b'', data_lba=None, *, audio_tracks=None, disc_set=0, continuation=False, resident_boot=False, buffered_audio=False, title_track=0):
    format_tag = b'PTS1' if audio_tracks is None else b'PTS2'
    if disc_set and (audio_tracks is None or not 1 <= disc_set <= 0xffffffff or not 1 <= disc_id <= 0xffffffff):
        raise ValueError('Rev 3 requires PTS2 and nonzero unsigned disc/set IDs')
    if resident_boot and (not disc_set or continuation or len(accelerator) > 512 * 1024):
        raise ValueError('Resident boot needs a Rev 3 disc set and an executable up to 512 KiB')
    if buffered_audio and (not disc_set or not audio_tracks):
        raise ValueError('Buffered audio needs a shared-drive disc with CD tracks')
    if continuation and (not disc_set or accelerator or supervisor):
        raise ValueError('A continuation disc needs a set ID and no boot programs')
    track_sizes = []
    if audio_tracks is not None:
        if pcm or len(audio_tracks) > 99 or any(not track or len(track)%4 for track in audio_tracks):
            raise ValueError('Invalid PTS2 audio tracks')
        track_sizes = [len(track)//4 for track in audio_tracks]
        pcm = b''.join(audio_tracks)
    if title_track and not 3 <= title_track <= len(track_sizes)+1:
        raise ValueError('The dedicated title track must follow the first gameplay track')
    title_bytes = title.encode('utf-8')
    if not title_bytes or len(title_bytes) > 48 or b'\0' in title_bytes:
        raise ValueError('Disc title must be 1–48 UTF-8 bytes with no nulls')
    if (not continuation and (not accelerator or len(accelerator) % 4 or not supervisor)) or len(pcm) % 4:
        raise ValueError('Invalid program or stereo PCM length')
    boot = accelerator + supervisor
    first_available = 1 + (len(boot) + SECTOR - 1) // SECTOR
    if data_lba is None:
        data_lba = first_available
    if data_lba < first_available:
        raise ValueError('Data overlaps the boot programs')
    data_size = ((len(data) + SECTOR - 1) // SECTOR) * SECTOR
    header = struct.pack('<4s7I48s', format_tag, len(accelerator), len(supervisor),
                         data_lba + data_size // SECTOR, len(pcm) // 4, disc_id, len(track_sizes),
                         int(bool(disc_set)), title_bytes)
    header += struct.pack(f'<99II', *track_sizes, *([0]*(99-len(track_sizes))), disc_set)
    header += struct.pack('<I', int(resident_boot))
    header += struct.pack('<II', int(buffered_audio), title_track)
    return header.ljust(SECTOR, b'\0') + boot.ljust((data_lba-1)*SECTOR, b'\0') + data.ljust(data_size, b'\0') + pcm

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    asm = commands.add_parser('assemble')
    asm.add_argument('source', type=Path)
    asm.add_argument('output', type=Path)
    pack = commands.add_parser('pack')
    for argument in ('accelerator', 'supervisor', 'output'):
        pack.add_argument(argument, type=Path)
    pack.add_argument('--title', required=True)
    pack.add_argument('--id', required=True, type=lambda value: int(value, 0))
    pack.add_argument('--data', type=Path)
    pack.add_argument('--pcm', type=Path)
    pack.add_argument('--data-lba', type=int)
    pack.add_argument('--pts2', action='store_true')
    pack.add_argument('--track', type=Path, action='append', default=[])
    pack.add_argument('--disc-set', type=lambda value: int(value, 0), default=0)
    pack.add_argument('--resident-boot', action='store_true', help='Load the accelerator program into RAM at $2000')
    pack.add_argument('--continuation', action='store_true',
                      help='Pack media only. Pass - for both boot program paths.')
    args = parser.parse_args()
    if args.command == 'assemble':
        output = assemble(args.source.read_text(encoding='utf-8'))
    else:
        if args.continuation and (args.accelerator != Path('-') or args.supervisor != Path('-')):
            pack.error('pass - for both boot program paths with --continuation')
        boot = (b'', b'') if args.continuation else (args.accelerator.read_bytes(), args.supervisor.read_bytes())
        output = pack_disc(args.title, args.id, *boot,
                           args.data.read_bytes() if args.data else b'',
                           args.pcm.read_bytes() if args.pcm else b'', args.data_lba,
                           audio_tracks=[track.read_bytes() for track in args.track] if args.pts2 or args.track or args.disc_set else None,
                           disc_set=args.disc_set, continuation=args.continuation, resident_boot=args.resident_boot)
    args.output.write_bytes(output)

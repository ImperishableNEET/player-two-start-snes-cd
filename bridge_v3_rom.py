"""Revision 3 asset test cartridge and data-sector payloads."""
from struct import pack, pack_into


def _tile(rows):
    """Eight 4-bit indexed rows to one planar SNES 4bpp tile."""
    return bytes(sum(((int(c) >> plane) & 1) << (7-x) for x, c in enumerate(row))
                 for pair in (0, 2) for row in rows for plane in (pair, pair+1))



DATA_LBA = 32
SECTORS_PER_ASSET = 4
ASSET_LBAS = (32, 40, 36)
ASSET_RECORD_BYTES = 42


def _color(r, g, b):
    return r | g << 5 | b << 10


def asset_data(variant=0):
    """Build sector-aligned assets in on-disc LBA order."""
    motifs = (
        ('10000002', '01000020', '00100200', '00033000', '00033000', '00200100', '02000010', '20000001'),
        ('00002000', '00023200', '00222220', '02333332', '00222220', '00023200', '00002000', '10000001'),
        ('00333300', '03222230', '32000023', '32011023', '32011023', '32000023', '03222230', '00333300'),
    )
    alternate = (
        ('33000000', '03300001', '00330010', '00033100', '10003300', '01000330', '00100033', '00010003'),
        ('01232102', '12321012', '23210123', '32101230', '21012300', '10123001', '01230012', '12300123'),
        ('30003000', '03000300', '00300030', '00030003', '10001000', '01000100', '00100010', '00010001'),
    )
    palette = (
        ((1, 5, 9), (2, 10, 16), (6, 19, 24), (15, 25, 30)),
        ((8, 4, 1), (19, 7, 2), (27, 14, 2), (31, 24, 7)),
        ((4, 1, 10), (9, 4, 20), (21, 8, 28), (31, 16, 30)),
    )
    alternate_palette = (
        ((1, 7, 3), (2, 13, 6), (3, 23, 12), (15, 31, 19)),
        ((7, 0, 4), (18, 1, 8), (27, 5, 14), (31, 15, 23)),
        ((7, 5, 1), (16, 12, 1), (23, 20, 2), (31, 29, 14)),
    )
    groups = []
    for asset_id in sorted(range(3), key=ASSET_LBAS.__getitem__):
        entries = (alternate_palette if variant else palette)[asset_id]
        record = _tile((alternate if variant else motifs)[asset_id])
        record += pack('<4HBB', *(_color(*rgb) for rgb in entries), asset_id, int(bool(variant)))
        assert len(record) == ASSET_RECORD_BYTES
        groups.append(record.ljust(SECTORS_PER_ASSET * 2048, b'\xff'))
    return b''.join(groups)


def supervisor_rom() -> bytes:
    # Reset enters emulation mode (8-bit A/X/Y, DBR and direct page zero).
    code = bytearray()
    data = bytearray()

    def emit(*values):
        code.extend(values)

    def store(address, value):
        emit(0xa9, value, 0x8d, address & 255, address >> 8)

    def dma(channel, mode, port, bank, pointer, length):
        for i, value in enumerate(pack('<BBHBH', mode, port, pointer, bank, length)):
            store(0x4300 + 16*channel + i, value)
        if channel == 0:
            store(0x420b, 1)

    def source(channel, mode, port, block):
        pointer = 0x9000 + len(data)
        data.extend(block)
        dma(channel, mode, port, 0, pointer, len(block))

    def long_load(offset):
        emit(0xaf, offset & 255, offset >> 8, 0x70)

    def long_store(offset):
        emit(0x8f, offset & 255, offset >> 8, 0x70)

    def long_write(offset, value):
        emit(0xa9, value)
        long_store(offset)

    labels = {}
    jumps = []

    def label(name):
        labels[name] = len(code) + 0x8000

    def jump(name):
        jumps.append((len(code) + 1, name))
        emit(0x4c, 0, 0)

    def conditional_jump(inverse, name):
        # An inverted branch skips a long-form JMP.
        emit(inverse, 3)
        jump(name)

    def request_current_asset():
        long_load(0x111)
        long_store(0x1e5)
        long_load(0x110)
        emit(0x1a)                            # INC A
        long_store(0x110)
        long_store(0x1e4)
        long_write(0x1eb, 1)

    def branch(op, target):
        delta = target - len(code) - 2
        assert -128 <= delta <= 127
        emit(op, delta & 255)

    def read_pad(port, line, pad):
        # The first bit returned is B. Rotate it into bit 0 after 16 reads.
        emit(0xa2, 16)                        # LDX #16
        loop = len(code)
        emit(0xad, port, 0x40)                # LDA $4016 or $4017
        emit(*([0x4a] * (1 + line)))         # LSR A, select data line
        emit(0x66, 1, 0x66, 0, 0xca)         # ROR $01 / ROR $00 / DEX
        branch(0xd0, loop)                    # BNE
        emit(0xa5, 0, 0x8f, pad*2, 0, 0x70)
        emit(0xa5, 1, 0x29, 15, 0x8f, pad*2+1, 0, 0x70)

    emit(0x78, 0xd8)                          # SEI / CLD
    store(0x4200, 0)                          # manual serial polling
    store(0x2100, 0x80)
    store(0x212c, 0x11)                       # BG1 and objects
    store(0x212d, 0)
    store(0x2130, 0)
    store(0x2131, 1)                          # add fixed color to BG1 only
    store(0x2132, 0xe0)
    store(0x2105, 1)                          # Mode 1
    store(0x2107, 4)                          # BG1 map at VRAM word $0400
    store(0x210b, 0)
    store(0x2101, 0)                          # OBJ and BG share pattern data
    store(0x2115, 0x80)
    store(0x2116, 0)
    store(0x2117, 0)
    grid = _tile(['22222222', '10000000', '10000000', '10000000',
                  '10001000', '10000000', '10000000', '10000000'])
    tick = _tile(['33333333'] + ['22100000']*3 + ['11000000']*4)
    cursor = _tile(['00033000', '00322300', '03211230', '32133123',
                    '32133123', '03211230', '00322300', '00033000'])
    source(0, 1, 0x18, bytes(32) + grid + tick + cursor)
    store(0x2116, 0)
    store(0x2117, 4)
    source(0, 1, 0x18, b''.join(pack('<H', 0 if y == 0 else 2 if x % 4 == 0 else 1)
                               for y in range(32) for x in range(32)))
    store(0x2102, 0)
    store(0x2103, 0)
    source(0, 0, 4, bytes([0, 240, 0, 0])*128 + bytes(32))
    for entry, colors in ((1, (0x00a0, 0x0201, 0x03cd)), (129, (0x00df, 0x035f, 0x7fff))):
        store(0x2121, entry)
        source(0, 0, 0x22, pack('<3H', *colors))
    ramp = bytes(0x80 | ((y % 32) ^ (31 if y & 32 else 0)) for y in range(224))
    source(1, 0, 0x32, b'\xf0'+ramp[:112]+b'\xf0'+ramp[112:]+b'\0')
    store(0x420c, 2)
    long_write(0x1f0, 8)
    long_write(0x115, 0xff)
    request_current_asset()
    frame = len(code)

    # Apply a completed page only when both mailbox and bank acknowledge it.
    long_load(0x1f1)
    emit(0xc9, 8)                            # CMP #active page
    conditional_jump(0xf0, 'draw')
    long_load(0x1e8)
    emit(0x29, 1)                            # mailbox event bit
    conditional_jump(0xd0, 'draw')
    long_load(0x1e0)
    emit(0x85, 3)                            # temporary response sequence
    long_load(0x110)
    emit(0xc5, 3)
    conditional_jump(0xf0, 'ack_only')
    long_load(0x124)
    conditional_jump(0xf0, 'record_ack')    # Keep current PPU set on failed read.
    store(0x2116, 16)                        # Replace BG tile 1
    store(0x2117, 0)
    dma(0, 1, 0x18, 0x70, 0x0200, 32)
    store(0x2121, 0)                         # Apply the disc palette to CGRAM
    dma(0, 0, 0x22, 0x70, 0x0220, 8)
    long_load(0x0228)
    long_store(0x115)
    long_load(0x0229)
    long_store(0x117)
    label('record_ack')
    emit(0xa5, 3)
    long_store(0x114)
    label('ack_only')
    long_write(0x1e9, 1)
    label('draw')
    emit(0xaf, 8, 0, 0x70)                    # previous heartbeat
    emit(0x8d, 0x0d, 0x21, 0x9c, 0x0d, 0x21) # BG1 horizontal scroll
    emit(0x9c, 0x0e, 0x21, 0x9c, 0x0e, 0x21)
    emit(0x9c, 2, 0x21, 0x9c, 3, 0x21)
    emit(0x8d, 4, 0x21)                       # OBJ 0 moves opposite BG1
    for value in (14, 3, 0x30):
        store(0x2104, value)
    store(0x2100, 15)
    for pad, port, line, select in ((0, 0x16, 0, 0xff), (1, 0x17, 0, 0xff),
                                    (2, 0x17, 1, 0xff), (3, 0x17, 0, 0x7f)):
        store(0x4201, select)                 # multitap pair on connector 2
        store(0x4016, 1)
        store(0x4016, 0)
        read_pad(port, line, pad)
    # Once the replacement media is ready, ask for the matching asset on it.
    long_load(0x11b)
    emit(0xc9, 2)
    conditional_jump(0xf0, 'read_button')
    long_write(0x11b, 0)
    request_current_asset()
    label('read_button')
    # A fresh B press requests the next asset once the host has acknowledged
    # the response. Keep sampling the button during a media swap.
    long_load(0)
    emit(0x29, 1, 0xaa, 0xc5, 2, 0x86, 2)   # mask B; retain previous state
    conditional_jump(0xd0, 'finish_input')   # unchanged
    emit(0x8a)                              # TXA
    conditional_jump(0xd0, 'finish_input')   # release
    long_load(0x11b)
    conditional_jump(0xf0, 'finish_input')
    long_load(0x114)
    emit(0x85, 3)
    long_load(0x110)
    emit(0xc5, 3)
    conditional_jump(0xf0, 'finish_input')   # pending request
    long_load(0x111)
    emit(0x1a, 0xc9, 3)                     # next asset, wrap at 3
    emit(0xd0, 2, 0xa9, 0)
    long_store(0x111)
    request_current_asset()
    label('finish_input')
    emit(0xaf, 8, 0, 0x70, 0x1a, 0x8f, 8, 0, 0x70)  # heartbeat
    for op in (0x30, 0x10):                   # wait for end, then start of VBlank
        poll = len(code)
        emit(0xad, 0x12, 0x42)
        branch(op, poll)
    emit(0x4c, frame & 255, 0x80 + (frame >> 8))

    for offset, name in jumps:
        pack_into('<H', code, offset, labels[name])
    assert len(code) <= 4096 and len(data) <= 0x6fc0
    rom = (code.ljust(4096, b'\xff') + data).ljust(32768, b'\xff')
    rom[0x7fc0:0x7fd5] = b'PTS3 ASSET CHECK'.ljust(21)
    rom[0x7fd5:0x7fdc] = bytes([0x20, 0x02, 5, 3, 1, 0, 0])
    pack_into('<H', rom, 0x7ffc, 0x8000)
    pack_into('<HH', rom, 0x7fdc, 0xffff, 0)
    checksum = sum(rom) & 0xffff
    pack_into('<HH', rom, 0x7fdc, checksum ^ 0xffff, checksum)
    return bytes(rom)

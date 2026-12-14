"""Build the PTS2 bridge cartridge, a 32 KiB LoROM with 8 KiB shared SRAM."""
from struct import pack, pack_into


def _tile(rows):
    """Eight 4-bit indexed rows to one planar SNES 4bpp tile."""
    return bytes(sum(((int(c) >> plane) & 1) << (7-x) for x, c in enumerate(row))
                 for pair in (0, 2) for row in rows for plane in (pair, pair+1))


def supervisor_rom() -> bytes:
    # Reset enters emulation mode (8-bit A/X/Y, DBR and direct page zero).
    code = bytearray()
    data = bytearray()

    def emit(*values):
        code.extend(values)

    def store(address, value):
        emit(0xa9, value, 0x8d, address & 255, address >> 8)

    def source(channel, mode, port, block):
        # Data begins at $00:9000. Channel 0 initializes VRAM/OAM via DMA.
        # Channel 1 writes a fixed blue component to COLDATA every scanline.
        pointer = 0x9000 + len(data)
        data.extend(block)
        for i, value in enumerate(pack('<BBHBH', mode, port, pointer, 0, len(block))):
            store(0x4300 + 16*channel + i, value)
        if channel == 0:
            store(0x420b, 1)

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
    frame = len(code)
    emit(0x9c, 0x21, 0x21)                    # STZ CGADD
    emit(0xaf, 0, 1, 0x70, 0x29, 31)          # LDA $700100 / AND #31
    emit(0x8d, 0x22, 0x21, 0x9c, 0x22, 0x21) # CGDATA low, high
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
    emit(0xaf, 8, 0, 0x70, 0x1a, 0x8f, 8, 0, 0x70)  # heartbeat
    for op in (0x30, 0x10):                   # wait for end, then start of VBlank
        poll = len(code)
        emit(0xad, 0x12, 0x42)
        branch(op, poll)
    emit(0x4c, frame & 255, 0x80 + (frame >> 8))

    assert len(code) <= 4096 and len(data) <= 0x6fc0
    rom = (code.ljust(4096, b'\xff') + data).ljust(32768, b'\xff')
    rom[0x7fc0:0x7fd5] = b'PTS2 BRIDGE'.ljust(21)
    rom[0x7fd5:0x7fdc] = bytes([0x20, 0x02, 5, 3, 1, 0, 0])
    pack_into('<H', rom, 0x7ffc, 0x8000)
    pack_into('<HH', rom, 0x7fdc, 0xffff, 0)
    checksum = sum(rom) & 0xffff
    pack_into('<HH', rom, 0x7fdc, checksum ^ 0xffff, checksum)
    return bytes(rom)

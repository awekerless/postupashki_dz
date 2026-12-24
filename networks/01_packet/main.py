import sys
import ipaddress

HALF_BYTE = 1
BYTE      = 2 * HALF_BYTE

INT_BASE = 16

def ethernet_reader(frame: str) -> tuple[bool, str]:
    src_dst_len = BYTE * 6
    eth_type_len = BYTE * 2

    dst = frame[0:src_dst_len]
    src = frame[src_dst_len:src_dst_len * 2]
    eth_type = f'0x{frame[src_dst_len * 2: src_dst_len * 2 + eth_type_len]}'

    print('eth.dst', ':'.join(dst[i: i + BYTE] for i in range(0, len(dst), 2)))
    print('eth.src', ':'.join(src[i: i + BYTE] for i in range(0, len(src), 2)))
    print('eth.ethertype', eth_type)

    if eth_type == '0x0800':
        return True, frame[src_dst_len * 2 + eth_type_len:]

    return False, ''


def ip_reader(frame: str) -> tuple[int, int, str]:
    ip_version = frame[0: HALF_BYTE]
    print('ip.version', ip_version)
    ihl_bytes = int(frame[HALF_BYTE: BYTE], INT_BASE) * (2 * BYTE)
    print('ip.ihl_bytes', ihl_bytes)
    dscp = frame[BYTE: BYTE * 2]
    total_length = int(frame[BYTE * 2: BYTE * 4], INT_BASE)
    print('ip.total_length', total_length)

    frame = frame[:BYTE * total_length]

    iden = f'0x{frame[BYTE * 4: BYTE * 6]}'
    print('ip.id', iden)

    flags_and_offset = int(frame[BYTE * 6: BYTE * 8], INT_BASE)
    ip_flags = []
    if flags_and_offset & 0x4000:
        ip_flags.append('DF')
    if flags_and_offset & 0x2000:
        ip_flags.append('MF')
    print('ip.flags', 'none' if not ip_flags else ','.join(ip_flags))

    frag_offset = (flags_and_offset & 0x1fff) * 8
    print('ip.frag_offset', frag_offset)

    ttl = int(frame[BYTE * 8: BYTE * 9], INT_BASE)
    print('ip.ttl', ttl)
    protocol = int(frame[BYTE * 9: BYTE * 10], INT_BASE)
    print('ip.protocol', protocol)
    check_sum = frame[BYTE * 10: BYTE * 12]
    print(check_sum)
    src = ipaddress.ip_address(int(frame[BYTE * 12: BYTE * 16], INT_BASE))
    print('ip.src', src)
    dst = ipaddress.ip_address(int(frame[BYTE * 16: BYTE * 20], INT_BASE))
    print('ip.dst', dst)
    ip_frame = frame[:BYTE * ihl_bytes]
    ch_sum = 0
    for i in range(0, len(ip_frame), BYTE * 2):
        ch_sum += int(ip_frame[i: i + BYTE * 2], INT_BASE)
        ch_sum = (ch_sum & 0xffff) + (ch_sum >> INT_BASE)

    print('ip.checksum_valid', 'true' if ~ch_sum & 0xffff == 0 else 'false')

    return protocol, total_length, frame[BYTE * ihl_bytes:]

def tcp_reader(frame: str) -> str:
    print('tcp.src_port', int(frame[0: BYTE * 2], INT_BASE))
    print('tcp.dst_port', int(frame[BYTE * 2: BYTE * 4], INT_BASE))
    print('tcp.seq', int(frame[BYTE * 4: BYTE * 8], INT_BASE))
    print('tcp.ack', int(frame[BYTE * 8: BYTE * 12], INT_BASE))

    data_offset_bytes = int(frame[BYTE * 12: BYTE * 12 + HALF_BYTE], INT_BASE) * (2 * BYTE)
    print('tcp.data_offset_bytes', data_offset_bytes)

    fl = int(frame[BYTE * 13: BYTE * 14], INT_BASE)
    flags = []
    fl = bin(fl)[2:].zfill(6)[::-1]
    if int(fl[0]):
        flags.append('FIN')
    if int(fl[1]):
        flags.append('SYN')
    if int(fl[2]):
        flags.append('RST')
    if int(fl[3]):
        flags.append('PSH')
    if int(fl[4]):
        flags.append('ACK')
    if int(fl[5]):
        flags.append('URG')
    print('tcp.flags', 'none' if not flags else ','.join(flags))
    print('tcp.window', int(frame[BYTE * 14: BYTE * 16], INT_BASE))

    return frame[BYTE * data_offset_bytes:]

def udp_reader(frame: str) -> str:
    print('udp.src_port', int(frame[0: BYTE * 2], INT_BASE))
    print('udp.dst_port', int(frame[BYTE * 2: BYTE * 4], INT_BASE))
    print('udp.length', int(frame[BYTE * 4: BYTE * 6], INT_BASE))

    return frame[BYTE * 8:]


if __name__ == '__main__':
    frame = sys.stdin.read().replace('\n', '').replace('\r', '').replace(' ', '').replace(':', '').lower()

    is_ipv4, frame1 = ethernet_reader(frame)

    if is_ipv4:
        protocol, total_length, frame2 = ip_reader(frame1)
        if protocol == 6:
            frame2 = tcp_reader(frame2)
        elif protocol == 17:
            frame2 = udp_reader(frame2)

        print('payload.length', len(frame2) // BYTE)

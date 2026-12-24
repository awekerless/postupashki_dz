import argparse
import binascii
import ipaddress
import sys
import socket
import time


INT_TYPE_CODES = {1: "A", 2: "NS", 5: "CNAME", 15: "MX", 16: "TXT", 28: "AAAA"}
HEX_TYPE_CODES = {"A": '0001', "NS": '0002', "CNAME": '0005', "MX": '000f', "TXT": '0010', "AAAA": '001c'}
ERR_CODES      = {'0': 'NOERROR', '1': 'FORMERR', '2': 'SERVFAIL', '3': 'NXDOMAIN', '5': 'REFUSED'}

HALF_BYTE = 1
BYTE      = HALF_BYTE * 2


def build_question(name: str, qtype: str) -> tuple[str, int]:
    header = '111101000001000000000000'
    labels = name.split('.')
    question = ''
    for label in labels:
        question += hex(len(label))[2:].zfill(2) + ''.join(hex(ord(i))[2:].zfill(2) for i in label)
    name = question
    question += '00'
    question += HEX_TYPE_CODES[qtype]
    question += '0001'

    return binascii.unhexlify(header + question), len(question) // 2


def read_dns_name(packet: str, offset_len: int) -> tuple[str, int]:
    labels = []
    curr = offset_len
    step = 0
    jumped = False

    while True:
        first_byte = int(packet[curr * BYTE: (curr + HALF_BYTE) * BYTE], 16)
        print(first_byte)

        if (first_byte & 0xc0) == 0xc0:
            pointer = int(packet[curr * BYTE: (curr + BYTE) * BYTE], 16) & 0x3fff
            if not jumped:
                step += BYTE
                jumped = True
            curr = pointer
            continue

        if first_byte == 0:
            if not jumped:
                step += HALF_BYTE
            break

        curr += HALF_BYTE
        if not jumped:
            step += HALF_BYTE + first_byte
        label = packet[curr * BYTE: (curr + first_byte) * BYTE]
        labels.append(''.join(chr(int(label[i: i + BYTE], 16)) for i in range(0, len(label), BYTE)))
        curr += first_byte

    return '.'.join(labels) + '.', step


def read_answer(answer: str, question_len: int, cache_key: tuple[str, str], cache: dict[str, str]) -> tuple[bool, str]:
    packet = answer
    print('id', answer[:BYTE* 2])
    if answer[:BYTE * 2] != '1111':
        return False, ''
    print('is_answer', answer[BYTE * 2: BYTE * 2 + HALF_BYTE] == '8')
    if answer[BYTE * 2: BYTE * 2 + HALF_BYTE] != '8':
        return False, ''

    status = answer[BYTE * 3 + HALF_BYTE: BYTE * 4]
    if status in ERR_CODES:
        status = ERR_CODES[status]
    else:
        status = f'EER_CODE{int(status, 16)}'

    qanser = int(answer[BYTE * 6: BYTE * 8], 16)
    offset_bytes = 12 + question_len
    answer = answer[offset_bytes * BYTE:]

    min_ttl = 0xffffffff

    answers = []

    for i in range(qanser):
        name, name_len = read_dns_name(packet, offset_bytes)
        answer = answer[name_len * BYTE:]
        offset_bytes += name_len

        atype = INT_TYPE_CODES.get(int(answer[:BYTE * 2], 16), f'EER_CODE{int(answer[:BYTE * 2], 16)}')
        ttl = int(answer[BYTE * 4: BYTE * 8], 16)
        rdlength = int(answer[BYTE * 8: BYTE * 10], 16)
        print(atype, ttl, rdlength)
        min_ttl = min(min_ttl, ttl)

        rdata_offset_bytes = offset_bytes + 10
        rdata = answer[BYTE * 10: (rdlength + 10) * BYTE]

        skip_error = False
        if atype in ['A', 'AAAA']:
            if len(rdata) // BYTE == 4:
                a = f'answer {atype} {ipaddress.IPv4Address(int(rdata, 16))} {ttl}'
            elif len(rdata) // BYTE == 16:
                a = f'answer {atype} {ipaddress.IPv6Address(int(rdata, 16))} {ttl}'
        elif atype in ['NS', 'CNAME']:
            cname, _ = read_dns_name(packet, rdata_offset_bytes)
            a = f'answer {atype} {cname} {ttl}'
        elif atype == 'TXT':
            chain = []
            cname = rdata
            while cname:
                chain.append(''.join(chr(int(cname[BYTE + j: BYTE * 2 + j], 16)) for j in range(0, int(cname[:BYTE], 16) * BYTE, BYTE)))
                cname = cname[BYTE + int(cname[0: BYTE], 16) * BYTE:]
            a = f'answer TXT {"".join(chain)} {ttl}'
        elif atype == 'MX':
            priority = rdata[:2 * BYTE]
            cname, _ = read_dns_name(packet, rdata_offset_bytes + 2)
            a = f'answer {atype} {int(priority, 16)} {cname} {ttl}'
        else:
            skip_error = True

        answer = answer[BYTE * 10 + rdlength * BYTE:]
        offset_bytes += 10 + rdlength

        if skip_error:
            continue

        print(a)

        answers.append(a)

    if status == 'NOERROR' and len(answers) > 0 and  min_ttl > 0:
        cache[cache_key] = {'ttl': min_ttl + time.monotonic(), 'answer': answers}

    return True, f'status {status}'


def handle_timeout() -> None:
    print('status TIMEOUT')
    print('end')
    sys.exit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('server')
    parser.add_argument('port', type=int)
    args = parser.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    cached = {}

    for request in sys.stdin:
        request = request.strip()
        if not request:
            continue

        name, qtype = request.split()
        q_str = (name.lower(), qtype)

        print(f'query {name} {qtype}')

        if q_str in cached.keys():
            if cached[q_str]['ttl'] - time.monotonic() > 0:
                print('\n'.join(cached[q_str]['answer']))
                print('status', 'NOERROR')
                print('end')
                continue

        q, quest = build_question(name, qtype)
        timeout = time.monotonic() + 5.0
        sock.sendto(q, (args.server, args.port))

        while True:
            remain_time = timeout - time.monotonic()
            if remain_time <= 0:
                handle_timeout()

            sock.settimeout(remain_time)
            try:
                data, _ = sock.recvfrom(4096)
            except Exception as e:
                handle_timeout()
            c, status = read_answer(binascii.hexlify(data).decode('utf-8'), quest, q_str, cached)
            if c:
                print(status)
                break

        print('end')

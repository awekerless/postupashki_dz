import sys


def is_printable_ascii(data: bytes) -> bool:
    return all(0x20 <= b <= 0x7e for b in data)


if __name__ == '__main__':
    msgs = sys.stdin.buffer.read()

    if b'\r\n\r\n' not in msgs:
        if b'\r\n' not in msgs:
            print('error', 'bad_start_line')
        else:
            print('error', 'bad_header')
        sys.exit(1)

    head_bytes, raw_body = msgs.split(b'\r\n\r\n', maxsplit=1)
    lines = head_bytes.split(b'\r\n')

    try:
        req_resp = lines[0].decode('ascii')
        method_or_http, target_or_status, http_or_reason = req_resp.split(' ', maxsplit=2)
        if method_or_http == 'HTTP/1.1':
            if not (target_or_status.isdecimal() and 99 < int(target_or_status) < 1000):
                raise ValueError('bad_start_line')
            if not is_printable_ascii(http_or_reason.encode('ascii')):
                raise ValueError('bad_start_line')
            print('type', 'response')
            print('version', 'HTTP/1.1')
            print('status', target_or_status)
            print('reason', http_or_reason)
        elif http_or_reason == 'HTTP/1.1':
            if not method_or_http or not target_or_status:
                raise ValueError('bad_start_line')
            if not is_printable_ascii(method_or_http.encode('ascii')) or not is_printable_ascii(target_or_status.encode('ascii')):
                raise ValueError('bad_start_line')
            print('type', 'request')
            print('method', method_or_http)
            print('target', target_or_status)
            print('version', 'HTTP/1.1')
        else:
            raise ValueError('bad_start_line')
    except Exception:
        print('error', 'bad_start_line')
        sys.exit(1)

    headers = {}
    for line_bytes in lines[1:]:
        try:
            if b':' not in line_bytes:
                raise ValueError('bad_header')
            name_bytes, value_bytes = line_bytes.split(b':', maxsplit=1)
            if not name_bytes or name_bytes != name_bytes.strip():
                raise ValueError('bad_header')
            if not all(0x21 <= b <= 0x7e for b in name_bytes):
                raise ValueError('bad_header')

            value_trimmed = value_bytes.strip(b' \t')
            if not all(0x20 <= b <= 0x7e or b == 0x09 for b in value_trimmed):
                raise ValueError('bad_header')

            name = name_bytes.decode('ascii').lower()
            value = value_trimmed.decode('ascii')

            if name == 'content-length' and not value.isdecimal():
                raise ValueError('bad_header')

            print('header', name, value)
            headers[name] = value
        except Exception:
            print('error', 'bad_header')
            sys.exit(1)

    chunked = headers.get('transfer-encoding', '').lower() == 'chunked'
    body = b''

    if chunked:
        pos = 0
        body_parts = []
        try:
            while True:
                crlf_idx = raw_body.find(b'\r\n', pos)
                if crlf_idx == -1:
                    raise ValueError('bad_chunk')

                size_line = raw_body[pos: crlf_idx]
                size_hex = size_line.split(b';', maxsplit=1)[0].strip()
                if not size_hex:
                    raise ValueError('bad_chunk')

                part_len = int(size_hex, 16)
                if part_len < 0:
                    raise ValueError('bad_chunk')

                pos = crlf_idx + 2

                if part_len == 0:
                    if pos == len(raw_body):
                        break
                    if raw_body[pos: pos + 2] == b'\r\n':
                        pos += 2
                        break
                    end_trailer = raw_body.find(b'\r\n\r\n', pos)
                    if end_trailer != -1:
                        pos = end_trailer + 4
                        break
                    raise ValueError('bad_chunk')

                if pos + part_len + 2 > len(raw_body):
                    raise ValueError('bad_chunk')

                chunk_data = raw_body[pos: pos + part_len]
                if raw_body[pos + part_len: pos + part_len + 2] != b'\r\n':
                    raise ValueError('bad_chunk')

                body_parts.append(chunk_data)
                pos += part_len + 2

            body = b''.join(body_parts)
        except Exception:
            print('error', 'bad_chunk')
            sys.exit(1)
    else:
        int_body_len = int(headers['content-length']) if 'content-length' in headers else 0
        if len(raw_body) < int_body_len:
            print('error', 'incomplete_body')
            sys.exit(1)
        body = raw_body[:int_body_len]

    print('body.length', len(body))
    if len(body) > 0 and is_printable_ascii(body):
        print('body.text', body.decode('ascii'))

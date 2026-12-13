import sys


if __name__ == '__main__':
    msgs = sys.stdin.read().split('\r\n')

    req_resp = msgs[0]
    try:
        method_or_http, target_or_status, http_or_reason = req_resp.split(' ', maxsplit=2)
        if 'HTTP/1.1' in method_or_http:
            print('type', 'response')
            print('version', 'HTTP/1.1')
            print('status', target_or_status)
            print('reason', http_or_reason)
        elif http_or_reason == 'HTTP/1.1':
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
    for i in range(1, len(msgs)):
        if msgs[i]:
            try:
                if ' :' in msgs[i]:
                    raise ValueError('bad_header')
                name, value = msgs[i].split(':', maxsplit=1)
                if name.strip().lower() == 'content-length':
                    int(value)
                print('header', name.lower().strip(), value.strip())
                headers[name.lower().strip()] = value.strip()
                continue
            except Exception:
                print('error', 'bad_header')
                sys.exit(1)
        break

    body_len = '0'
    chunked = False
    if 'content-length' in headers:
        body_len = headers['content-length']
    if 'transfer-encoding' in headers:
        chunked = True

    if not chunked:
        print('body.length', body_len)

    int_body_len = int(body_len)

    need_print = False
    if not chunked and int_body_len > 0:
        body = msgs[i + 1][:int_body_len]
        for b in body:
            if 0x20 <= int(bytes(b.encode()).hex(), 16) <= 0x7e:
                need_print = True
            else:
                need_print = False
                break
        if need_print:
            if len(body) != int_body_len:
                try:
                    msgs[i + 2]
                except Exception:
                    print('error', 'incomplete_body')
                    sys.exit(1)
            print('body.text', body)

    need_print = False
    int_body_len = 0
    if chunked:
        body = ''
        for j in range(i + 1, len(msgs), 2):
            try:
                part_len = int(msgs[j].split(';')[0], 16)
                int_body_len += part_len

                if part_len == 0:
                    break

                body += msgs[j + 1]
                if len(msgs[j + 1]) != part_len:
                    raise ValueError('bad_chunk')

            except Exception:
                print('error', 'bad_chunk')
                sys.exit(1)

        print('body.length', int_body_len)
        print('body.text', body)


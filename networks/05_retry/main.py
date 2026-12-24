import argparse
import sys
import requests
import time
import random


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('address', help='полный адрес вида "http://127.0.0.1:8080/resource"')
    parser.add_argument('--method', type=str, default='GET', help='метод запроса (по умолчанию GET)')
    parser.add_argument('--max-attempts', type=int, default=5, help='предельное число попыток, включая первую (по умолчанию 5)')
    parser.add_argument('--idempotency-key', type=str, default='', help='ключ идемпотентности; передаётся в заголовке "Idempotency-Key"')

    args = parser.parse_args()

    is_failure = True
    for i in range(1, args.max_attempts + 1):
        response = None
        retry = False
        status = True
        text = ''
        try:
            response = requests.request(method=args.method, url=args.address, timeout=5, headers={'Idempotency-Key': args.idempotency_key}, allow_redirects=False)
        except Exception as e:
            retry = True
            status = False
            text = str(e)


        if response is not None and response.status_code in [429, 500, 502, 503, 504]:
            retry = True

        if args.method == 'POST':
            if args.idempotency_key:
                retry = True
            else:
                retry = False

        print('attempt', i, 'status' if status else 'error', response.status_code if status else (response.text if response is not None else text))
        if response is not None and 200 <= response.status_code < 400:
            print('result', 'success', 'attempts', i)
            is_failure = False
            break
        if response is not None and response.status_code in [400, 401, 403, 404, 422]:
            break

        if retry and i < args.max_attempts:
            sleep_ms = random.randint(0, min(2000, 200 * 2**i))
            if response is not None and response.headers.get('Retry-After', ''):
                sleep_ms = int(response.headers['Retry-After']) * 1000
            print('sleep_ms', sleep_ms)
            time.sleep(sleep_ms / 1000)
        else:
            break

    if is_failure:
        print('result', 'failure', 'attempts', i)
        sys.exit(1)

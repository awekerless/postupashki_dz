import argparse
import ipaddress


def parse_ip(addr: str):
    try:
        ipv4_network = ipaddress.IPv4Network(addr, strict=False)
    except Exception:
        raise f'Invalid pair addr/prefix: {addr}'
    prefix = ipv4_network.prefixlen
    print('network', ipv4_network.network_address)
    print('broadcast', ipv4_network.broadcast_address if prefix < 31 else 'none')
    print('netmask', ipv4_network.netmask)
    print('prefix', prefix)
    hosts = list(ipv4_network.hosts()) if prefix != 0 else ['0.0.0.1', '255.255.255.254']
    l_hosts = len(hosts) if prefix != 0 else 2**32 - 2
    print('first', hosts[0])
    print('last', hosts[-1])
    print('hosts', l_hosts)


def parse_route(f_path: str, dest: str):
    res = {}
    with open(f_path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            addr, iface = line.split()
            try:
                ipv4_network = ipaddress.IPv4Network(addr, strict=False)
                ipv4_dest = ipaddress.IPv4Network(f'{dest}/32', strict=False)
            except Exception:
                raise f'Invalid pair addr/prefix: {addr} or {dest}'

            if ipv4_dest.subnet_of(ipv4_network):
                res[ipv4_network.prefixlen] = iface

    if res:
        key = sorted(res)[-1]
        print('via', res[key])
        print('prefix', key)
        return
    print('unreachable true')
    raise 'unreachable true'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest='command', required=True)
    subnet_parser = subparsers.add_parser('subnet')
    subnet_parser.add_argument('address')

    route_parser = subparsers.add_parser('route')
    route_parser.add_argument('file')
    route_parser.add_argument('destination')

    args = parser.parse_args()

    if args.command == 'subnet':
        parse_ip(args.address)
    elif args.command == 'route':
        parse_route(args.file, args.destination)

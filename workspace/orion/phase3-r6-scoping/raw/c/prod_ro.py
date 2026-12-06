import subprocess, sys, json
KEY = '/home/hermes/.ssh/orion-prod_ed25519'


def ro(*args):
    r = subprocess.run(['ssh', '-i', KEY, '-o', 'IdentitiesOnly=yes', 'orion-prod@192.168.0.12', *args], capture_output=True, text=True, timeout=120)
    return r.stdout + (('\nSTDERR:' + r.stderr) if r.stderr.strip() else '')


def sql(q):
    return ro('sql-ro', "'" + q + "'")


R = '/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/c'


def q(s, name=None):
    o = sql(s)
    if name:
        open(R + '/prod-' + name + '.json', 'w').write(o)
    try:
        return json.loads(o)['rows']
    except Exception:
        print(o[:2000])
        return None


if __name__ == '__main__':
    print(sql(sys.argv[1]))

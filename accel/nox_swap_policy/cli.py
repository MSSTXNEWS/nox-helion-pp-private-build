import sys
from . import policy
if __name__ == "__main__":
    p = policy.load(sys.argv[1]); print(policy.validate(p), file=sys.stderr); sys.stdout.write(policy.render(p))

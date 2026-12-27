"""Run unittest outside the GUI. Count unique IDs and expand class-level skips."""
from collections import Counter
import os
from pathlib import Path
import sys
import unittest


def cases(suite):
    for entry in suite:
        if isinstance(entry, unittest.TestSuite):
            yield from cases(entry)
        else:
            yield entry.id()


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0, str(root))
    # These are the standalone tests, including their own FreeCAD test doubles.
    sys.modules['FreeCAD'] = sys.modules['FreeCADGui'] = None
    suite = unittest.TestLoader().discover('tests')
    names = Counter(cases(suite))
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    omitted = set()
    for test, reason in result.skipped:
        name = test.id()
        if name.startswith('setUpClass ('):
            prefix = name[len('setUpClass ('):-1] + '.'
            omitted.update(k for k in names if k.startswith(prefix))
        else:
            omitted.add(name)
    if '--list-skips' in sys.argv:
        for name in sorted(omitted):
            print(name)
    print('Unique tests', len(names), 'skipped', len(omitted),
          'reasons', Counter(why for _, why in result.skipped))
    if result.wasSuccessful():
        print('Passed', len(names.keys() - omitted))
    return not result.wasSuccessful()


if __name__ == '__main__':
    sys.exit(main())

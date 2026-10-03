#!/usr/bin/env python3
"""
xtralite atmospheric constituent observation acquisition and translation
"""
# Copyright 2022-2023 Brad Weir <briardew@gmail.com>. All rights reserved.
# Licensed under the Apache License 2.0, which can be obtained at
# http://www.apache.org/licenses/LICENSE-2.0
#
# Changelog:
# 2022-04-26	Initial commit
#
# Todo:
#===============================================================================

import sys
import argparse
from datetime import datetime

from xtralite import acquire, builder

# Read arguments
parser = argparse.ArgumentParser(
    description=__doc__,
    formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    epilog='supported names: ' + ', '.join(acquire.namelist),
)

# fmt: off
parser.add_argument('name', help='name of products to build ' +
    '(see list below)')
parser.add_argument(
    '--beg', dest='beg', metavar='YYYY-MM-DD', type=str,
    default='1980-01-01', help='begin date',
)
# Allow people to waste their time typing extra characters
parser.add_argument(
    '--begin', dest='beg', metavar='YYYY-MM-DD', type=str,
    default=datetime.now().strftime('%Y-%m-%d'), help=argparse.SUPPRESS,
)
parser.add_argument(
    '--end', metavar='YYYY-MM-DD', type=str,
    default=datetime.now().strftime('%Y-%m-%d'), help='end date',
)
parser.add_argument('--codas', action='store_true', help='prepare for codas')
parser.add_argument('--repro', action='store_true', help='reprocess/overwrite')
parser.add_argument('--head', default='data', help='head data directory')
# Doesn't really work, also wouldn't it be better to just pipe?
#parser.add_argument('--log', help='log file (default: stdout)')


def main():
    xlargs = vars(parser.parse_args())
    if xlargs['head'] is None:
        xlargs.pop('head')
    builder.build(**xlargs)


if __name__ == '__main__':
    sys.exit(main())

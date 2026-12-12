'''
TROPESS (AIRS, CrIS) support for xtralite
'''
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
from os import path, makedirs
from datetime import datetime
from time import sleep
import earthaccess
import requests


varlist = ['o3', 'co', 'ch4', 'nh3', 'pan', 'hdo']
satlist = ['airs', 'cris-s', 'cris-1']
satday0 = [datetime(2002, 8,30), datetime(2011,10, 1), datetime(2017,11, 1)]
namelist = ['tropess_' + vv for vv in varlist]

MAXTRIES = 10
SLEEPLEN = 60
PASSEXS = (
    requests.exceptions.HTTPError,
    requests.exceptions.SSLError,
    requests.exceptions.ReadTimeout,
    requests.exceptions.ConnectTimeout,
    requests.exceptions.ConnectionError,
)


def setup(jdnow, **xlargs):
    from xtralite.acquire import default
    from xtralite.translate.tropess import translate

    xlargs['translate'] = translate

    # Apply default version if unspecified
    if xlargs.get('ver', '*') == '*':
        if jdnow < datetime(2021, 4, 1):
            xlargs['ver'] = 'v1r'
        elif jdnow < datetime(2026, 6, 1):
            xlargs['ver'] = 'v1f'
        else:
            xlargs['ver'] = 'v2f'

    xlargs = default.setup(jdnow, **xlargs)

    return xlargs


def acquire(jdnow, **xlargs):
    xlnow = setup(jdnow, **xlargs)

    # Get retrieval arguments
    mod = xlnow.get('mod', '*')
    var = xlnow.get('var', '*')
    sat = xlnow.get('sat', '*')
    ver = xlnow.get('ver', '*')

    varup = var.upper()
    satlo = sat.lower()
    verxx = 'ORS' if ver[-1] == 'r' else 'FS'

    # Set archive directory (ardir)
    if satlo[:4] == 'airs':
        shorty = f'TRPSDL2{varup}AIRS{verxx}'
        fhead = f'TROPESS_AIRS-Aqua_L2_Standard_{varup}_'
    elif satlo[:6] == 'cris-s':
        shorty = f'TRPSDL2{varup}CRS{verxx}'
        fhead = f'TROPESS_CrIS-SNPP_L2_Standard_{varup}_'
    else:
        # Otherwise, assume cris-N
        shorty = f'TRPSDL2{varup}CRS{sat[-1]}{verxx}'
        fhead = f'TROPESS_CrIS-JPSS1_L2_Standard_{varup}_'

    xlnow['fhead'] = fhead
    xlnow['fhout'] = mod + '_' + var + '_' + sat + '_' + ver + '.'

    dirget = path.join(xlnow['daily'], f'Y{jdnow:%Y}')

    verget = ver[1:]
    verget = verget[:-1] if verget[-1].isalpha() else verget
    verget = verget[:-2] if verget[-2:] == '.0' else verget

    # Wrap download in a few tries in case of connection issues
    for nn in range(MAXTRIES):
        try:
            earthaccess.login(strategy='netrc')
            results = earthaccess.search_data(short_name=shorty, version=verget,
                granule_name=f'*{jdnow:%Y%m%d}*')
            urls = []
            for rr in results:
                urls += rr.data_links()

            if len(urls) == 0:
                print(f'No file for {shorty} on {jdnow:%Y-%m-%d}')
                return xlnow

            # This croaks (because of parallelism?), resort to requests instead below
            # files = earthaccess.download(urls, dirget)
            break
        except PASSEXS as e:
            print(f'{type(e).__name__}: {e}', file=sys.stderr)
            sleep(SLEEPLEN)
        except Exception:
            raise

    # Use requests for download since earthaccess croaks
    makedirs(dirget, exist_ok=True)
    files = [path.join(dirget, url.split('/')[-1]) for url in urls]
    with requests.Session() as ss:
        for url, file in zip(urls, files):
            print(f'Acquiring {file}')
            for nn in range(MAXTRIES):
                try:
                    if not path.isfile(file) or xlnow['repro']:
                        response = ss.get(url, stream=True, timeout=60)
                        response.raise_for_status()
                        with open(file, 'wb') as fid:
                            fid.write(response.content)
                    break
                except PASSEXS as e:
                    print(f'{type(e).__name__}: {e}', file=sys.stderr)
                    sleep(SLEEPLEN)
                except Exception:
                    raise

    return xlnow

"""
MOPITT support for xtralite
"""
# Copyright 2022-2023 Brad Weir <briardew@gmail.com>. All rights reserved.
# Licensed under the Apache License 2.0, which can be obtained at
# http://www.apache.org/licenses/LICENSE-2.0
#
# Changelog:
# 2022-04-26	Initial commit
#
# Todo:
# * This version still cannot take a version string, e.g., mopitt_tir_v7
# * This version still will choke if var is *
# ===============================================================================

import sys
from os import path, makedirs
from datetime import datetime
from time import sleep
import earthaccess
import requests


VNUMDEF = 10
VERDEF = 'v' + str(VNUMDEF) + 'r'
modname = 'mopitt'
varlist = ['tir', 'nir']
satlist = ['terra']
satday0 = [datetime(2000, 3, 1)]
namelist = [modname + '_' + vv for vv in varlist]

MAXTRIES = 10
SLEEPLEN = 60
PASSEXS = (
    requests.exceptions.HTTPError,
    requests.exceptions.SSLError,
    requests.exceptions.ReadTimeout,
    requests.exceptions.ConnectTimeout,
)


def setup(jdnow, **xlargs):
    from xtralite.acquire import default
    from xtralite.translate.mopitt import translate

    mod = modname
    sat = satlist[0]

    xlargs['mod'] = mod
    xlargs['sat'] = sat
    xlargs['ftail'] = '.he5'

    xlargs = default.setup(jdnow, **xlargs)

    # Fill unspecified version with default and
    # flip to forward stream based on date
    ver = xlargs['ver']
    if ver == '*':
        ver = VERDEF
    xlargs['ver'] = ver

    # Fill directory and filename templates (needs improvement)
    var = xlargs['var']
    head = xlargs['head']

    daily = path.join(head, mod, f'{var}_{ver}_daily')
    chunk = path.join(head, mod, f'{var}_{ver}_chunks')
    xlargs['daily'] = daily
    xlargs['prep'] = daily
    xlargs['chunk'] = chunk

    xlargs['fhout'] = f'{mod}_{var}_{ver}.'
    xlargs['fhead'] = f'MOP02{var[0].upper()}-'
    xlargs['translate'] = lambda fin, ftr: translate(fin, ftr, var)

    return xlargs


def acquire(jdnow, **xlargs):
    xlnow = setup(jdnow, **xlargs)
    ver = xlnow['ver']

    # Download
    year = str(jdnow.year)
    dirget = path.join(xlargs['daily'], f'Y{year}')

    shorty = xlnow['fhead'][:-1]
    granny = xlnow['fhead'] + f'{jdnow:%Y%m%d}-*'

    # This could be more robust, but I'm not sure v109f exists anymore
    verget = ver[1:-1]

    # Wrap download in a few tries in case of connection issues
    for nn in range(MAXTRIES):
        try:
            earthaccess.login(strategy='netrc')
            results = earthaccess.search_data(
                short_name=shorty, version=verget, granule_name=granny
            )
            urls = []
            for rr in results:
                urls += rr.data_links()

            if len(urls) == 0:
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

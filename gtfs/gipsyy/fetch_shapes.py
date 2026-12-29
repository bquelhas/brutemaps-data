#!/usr/bin/env python3
"""Fetch OSRM driving geometry for the Gipsyy stop patterns (cache in osrm_*.json)."""
import json, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STOPS = {
    'GIP_CASCAIS': (38.737605, -9.394938),
    'GIP_LIS_SETE_RIOS': (38.741715, -9.166017),
    'GIP_LIS_ORIENTE': (38.767528, -9.100702),
    'GIP_LIS_AEROPORTO': (38.76701, -9.127865),
    'GIP_SETUBAL': (38.530341, -8.885915),
    'GIP_EVORA': (38.568015, -7.917368),
    'GIP_POR_AEROPORTO': (41.235615, -8.669864),
    'GIP_POR_CAMPANHA': (41.15177, -8.58288),
    'GIP_AVEIRO': (40.6447, -8.639466),
    'GIP_VISEU': (40.661902, -7.915721),
    'GIP_VILAR_FORMOSO': (40.607566, -6.828194),
    'GIP_BADAJOZ': (38.866478, -6.975163),
    'GIP_MERIDA': (38.914708, -6.357813),
    'GIP_SALAMANCA': (40.970715, -5.674464),
    'GIP_MAD_SUR': (40.39476, -3.67777),
    'GIP_MAD_AEROPUERTO': (40.49552, -3.59515),
}
PATTERNS = {
    'GIP_SHAPE_LIS_MAD_131000915': ['GIP_CASCAIS','GIP_LIS_SETE_RIOS','GIP_LIS_ORIENTE','GIP_MERIDA','GIP_MAD_SUR','GIP_MAD_AEROPUERTO'],
    'GIP_SHAPE_LIS_MAD_133001215': ['GIP_CASCAIS','GIP_LIS_SETE_RIOS','GIP_LIS_ORIENTE','GIP_SETUBAL','GIP_EVORA','GIP_BADAJOZ','GIP_MERIDA','GIP_MAD_SUR','GIP_MAD_AEROPUERTO'],
    'GIP_SHAPE_LIS_MAD_131002130': ['GIP_CASCAIS','GIP_LIS_SETE_RIOS','GIP_LIS_AEROPORTO','GIP_LIS_ORIENTE','GIP_MAD_SUR','GIP_MAD_AEROPUERTO'],
    'GIP_SHAPE_LIS_MAD_131012115': ['GIP_LIS_AEROPORTO','GIP_LIS_ORIENTE','GIP_BADAJOZ','GIP_MAD_SUR','GIP_MAD_AEROPUERTO'],
    'GIP_SHAPE_MAD_LIS_131011000': ['GIP_MAD_AEROPUERTO','GIP_MAD_SUR','GIP_MERIDA','GIP_LIS_ORIENTE','GIP_LIS_SETE_RIOS','GIP_CASCAIS'],
    'GIP_SHAPE_MAD_LIS_131012315': ['GIP_MAD_AEROPUERTO','GIP_MAD_SUR','GIP_LIS_ORIENTE','GIP_LIS_AEROPORTO','GIP_LIS_SETE_RIOS','GIP_CASCAIS'],
    'GIP_SHAPE_MAD_LIS_131112359': ['GIP_MAD_AEROPUERTO','GIP_MAD_SUR','GIP_BADAJOZ','GIP_LIS_ORIENTE','GIP_LIS_AEROPORTO'],
    'GIP_SHAPE_MAD_LIS_133011915': ['GIP_MAD_SUR','GIP_MERIDA','GIP_BADAJOZ','GIP_EVORA','GIP_SETUBAL','GIP_LIS_ORIENTE','GIP_LIS_SETE_RIOS','GIP_CASCAIS'],
    'GIP_SHAPE_POR_MAD': ['GIP_POR_AEROPORTO','GIP_POR_CAMPANHA','GIP_AVEIRO','GIP_VISEU','GIP_VILAR_FORMOSO','GIP_SALAMANCA','GIP_MAD_SUR','GIP_MAD_AEROPUERTO'],
    'GIP_SHAPE_MAD_POR': ['GIP_MAD_AEROPUERTO','GIP_MAD_SUR','GIP_SALAMANCA','GIP_VILAR_FORMOSO','GIP_VISEU','GIP_AVEIRO','GIP_POR_CAMPANHA','GIP_POR_AEROPORTO'],
}
def main():
    for shape_id, seq in PATTERNS.items():
        path = HERE / f'osrm_{shape_id}.json'
        if path.exists():
            print('cached', path.name); continue
        coords = ';'.join(f'{STOPS[s][1]},{STOPS[s][0]}' for s in seq)
        url = f'https://router.project-osrm.org/route/v1/driving/{coords}?overview=full&geometries=polyline&steps=false'
        req = urllib.request.Request(url, headers={'User-Agent': 'personal-gtfs-gipsyy/1.0'})
        data = urllib.request.urlopen(req, timeout=60).read()
        path.write_bytes(data)
        print('fetched', path.name, len(data), flush=True)
        time.sleep(1.0)
if __name__ == '__main__':
    main()

"""
Housing Finance Branch Details — Web Dashboard

Run:  python webapp.py
Open: http://localhost:5000

Lists all companies on the left. Click a company to see Generate/Download buttons.
- Generate: runs the scraper and shows branch data in a table
- Download: downloads the branch data as CSV
"""

import os
import sys
import json
import csv
import io
import subprocess
import traceback
from pathlib import Path
from flask import Flask, render_template_string, jsonify, Response

app = Flask(__name__)
ROOT = Path(__file__).parent

# Company registry: (folder, display_name, json_file, status)
COMPANIES = [
    ("aavas_financiers", "Aavas Financiers Ltd", "aavas_branches.json", "working"),
    ("aptus_value_housing", "Aptus Value Housing Finance", "aptus_branches.json", "working"),
    ("bajaj_housing_finance", "Bajaj Housing Finance Ltd", "bajaj_branches.json", "working"),
    ("canfin_homes", "Can Fin Homes Ltd", "canfin_branches.json", "working"),
    ("gic_housing_finance", "GIC Housing Finance Ltd", "gic_branches.json", "working"),
    ("homefirst_finance", "Home First Finance Company", "homefirst_branches.json", "working"),
    ("hudco", "HUDCO", "hudco_offices.json", "working"),
    ("ind_bank_housing", "Ind Bank Housing Ltd", "indbank_branches.json", "working"),
    ("india_home_loan", "India Home Loan Ltd", "india_home_loan_branches.json", "working"),
    ("india_shelter_finance", "India Shelter Finance Corp", "india_shelter_branches.json", "working"),
    ("lic_housing_finance", "LIC Housing Finance Ltd", "lic_housing_branches.json", "working"),
    ("pnb_housing_finance", "PNB Housing Finance Ltd", "pnb_branches.json", "working"),
    ("srg_housing_finance", "SRG Housing Finance Ltd", "srg_branches.json", "working"),
    ("star_housing_finance", "Star Housing Finance Ltd", "star_hfl_branches.json", "working"),
    ("aadhar_housing", "Aadhar Housing Finance Ltd", "aadhar_branches.json", "working"),
    ("repco_home_finance", "Repco Home Finance Ltd", "repco_branches.json", "limited"),
    ("sammaan_capital", "Sammaan Capital Ltd", "sammaan_branches.json", "limited"),
    ("reliance_home_finance", "Reliance Home Finance (Authum)", "reliance_home_branches.json", "limited"),
    ("fynx_capital", "Fynx Capital Ltd", "fynx_branches.json", "limited"),
    ("ruparel_foods", "Ruparel Food Products Ltd", "ruparel_branches.json", "unavailable"),
    ("sahara_housingfina", "Sahara Housingfina Corp", "sahara_branches.json", "unavailable"),
]

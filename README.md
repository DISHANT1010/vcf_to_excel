# VCF to Excel

Upload a .vcf contacts file in the browser and download an Excel (.xlsx) file.

- Removes the Name, Phone2 and Email columns (only Number is kept)
- Removes the leading + and dashes from numbers
- Removes helpline numbers (default prefix 1800) and landline numbers (default prefixes 079, 0261); prefixes can be edited on the page
- Removes numbers that are not exactly 10 digits, longer or shorter (country code is not counted)
- Adds country code 91 to 10-digit numbers: 851-199-1259 -> 918511991259

## Run

Requires Python 3.9+.

Windows: double-click `run.bat`
Mac/Linux: `./run.sh`

Or manually:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000, upload your .vcf file, and click "Convert and download".

## Files

- app.py          Flask web server (upload and download)
- converter.py    VCF parsing, number formatting, Excel creation
- templates/      Web page
- static/         CSS and JavaScript
# vcf_to_excel

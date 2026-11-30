# Optional VIN filtering in Config

Enter or paste a complete VIN at the top of Config. Filtering runs locally;
the VIN is not sent to an online decoder. Clear VIN restores the full catalog,
including Manual and Not listed choices. The Clear VIN button provides a touch
shortcut.

The filter validates seventeen allowed characters and the North American check
digit, restricts manufacturer identifiers to North American GM, then uses model
year at position 10 and engine code at position 8. Engine displacement is obtained
from matching year/engine-code application records, rather than a universal
letter-to-engine table. Body letters are not interpreted as engine codes.
Year decoding concerns the historical catalog's 1980–2009 cycle; later-cycle VINs
are not silently interpreted as old vehicles.

Year, Engine, and Application / ECU lists all narrow to the matching catalog rows.
Invalid/incomplete VINs or missing matches leave no selectable application and
disable Save and connect. The user can correct or clear the VIN. No missing VIN
codes are invented for incomplete catalog entries. A valid VIN can still leave
several matching applications: this is a filter, not proof of the installed ECM,
PROM, emissions package, transmission or an engine replacement.

Save and connect stores the normalized VIN in the existing TOML selection section.
The selection must match the filter before it can be saved. Saving with a blank
VIN removes the saved VIN. Navigating away without saving discards the draft just
like other Config edits. No registry or additional settings file is used.

VIN structure and check-digit reference:
https://www.law.cornell.edu/cfr/text/49/565.25

Engine/application mappings:
https://winaldl.joby.se/aldldata.htm

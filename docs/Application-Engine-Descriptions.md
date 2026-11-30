# Application engine descriptions

The **1991 / 5.7L** named truck application is **GMC C1500 2WD pickup,
Chevrolet 350 (5.7L) TBI V8, 700R4 automatic (L05) (VIN: K) - A058**.
It retains the existing A058 decoder and provisional 1227747 ECM assignment.
Existing TOML selections using its earlier short name remain recognized.

The **1985 / 5.0L** chooser also includes **Pontiac Parisienne Chevrolet 305 V8,
four-barrel carburetor**, a named alias of the existing LG4 / VIN H CLCC
application. It uses the same decoder, wiring and logging behavior, and remains
available when filtering by the corresponding VIN. It does not identify a new
ECM part number or change the current vehicle selection.

The Config chooser shows a full, wrapping explanation below the selected application. VIN refers to character 8, and RPO to the GM engine option code. Body/platform identifiers remain separate. Stored selection identities and decoder choices are unchanged.

Descriptions use each application context, not a universal letter lookup. Unspecified VIN codes remain unspecified. Manual ECM families cover multiple engines and do not establish an installed engine identity.

## Sources and inherited inconsistencies

- [WinALDL application reference](https://winaldl.joby.se/aldldata.htm): source for application, RPO, VIN, displacement and fuel-system pairings.
- [GM A007](https://github.com/rchipka/Arduino-ALDL-160-baud/blob/master/datastreams/A007.DS): carburetor applications.
- [GM 1985 Oldsmobile VIN 9 service manual](https://charm.li/Oldsmobile/1985/Cutlass%20Salon%20V8-307%205.0L%20VIN%209%204-bbl%20HP/Repair%20and%20Diagnosis/): 307 high-performance four-barrel.
- [GM 1985 Buick VIN Y / 9 diagnostic chart](https://charm.li/Buick/1985/LeSabre%20V8-307%205.0L/Repair%20and%20Diagnosis/A%20L%20L%20Diagnostic%20Trouble%20Codes%20%28%20DTC%20%29/Testing%20and%20Inspection/Related%20Tests%2C%20Information%20and%20Procedures/C%20Charts/Chart%20C-7C%20Exhaust%20Gas%20Recirculation%20Check%20%28VIN%20Y%20%26%209%29/): 307 engine family.
- [GM 1985 Camaro VIN F service manual](https://charm.li/Chevrolet/1985/Camaro%20V8-305%205.0L%20VIN%20F%20FI/Repair%20and%20Diagnosis/): 305 tuned-port injection.
- [GM LF3 engine ordering description](https://www.gm.com/content/dam/company/no_search/heritage-archive-docs/vehicle-information-kits/chevrolet/1981-Chevrolet-El-Camino.pdf): Chevrolet 305 four-barrel engine family; does not establish later calibration compatibility.

The inherited VIN 5 / LB9 / CFI entry conflicts with the familiar VIN F / LB9 port-injection application and is explicitly marked for verification. The 1984 LM1 row says 5.0L rather than 5.7L; the LB1 row calls a 4.3L engine a V8. Those original rows are retained for selection compatibility, with discrepancy notes. No decoder behavior changes here.

## All distinct chooser entries

### 4.3L TBI CPC - (LB4) - (VIN: Z) - 86, 87 CARS - A030

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI - (LB4) - (VIN: Z) - 86,87,88 TRUCKS - A033

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L TBI - (L03) - (VIN: H) - 87,88 TRUCKS - A033

VIN H / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI - (L05) - (VIN: K) - 87,88 TRUCKS - A033

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8L TBI CPC - (LL2) - (VIN: R) - 86,87 TRUCKS - A035

VIN R / RPO LL2: 2.8L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8L TBI (LL2) (VIN: R) 88,89,90,91 TRUCKS - A040

VIN R / RPO LL2: 2.8L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.1L TBI (LG6) (VIN: D) 89 TRUCKS - A040

VIN D / RPO LG6: 3.1L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8L TBI (LL2) (VIN: R) 92 S TRUCK - A040

VIN R / RPO LL2: 2.8L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8L TBI (LL2) (VIN: R) 93 S TRUCK - A040

VIN R / RPO LL2: 2.8L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 89 TRUCKS - A058

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 90 91 S/T TRUCKS w/auto TRANS - A058

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 90 C/K/G/M/L/R/V TRUCKS - A058

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LU2) (VIN: B) 90 TRUCKS - A058

VIN B / RPO LU2: 4.3L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L TBI (L03) (VIN: H) 89, 90 TRUCKS - A058

VIN H / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI (L05) (VIN: K) 89 TRUCKS - A058

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI (L05) (VIN: K) 90 TRUCKS LIGHT DUTY EMISSIONS - A058

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 6.0L TBI (LS0) (VIN: P) 89 TRUCKS - A058

VIN P / RPO LS0: 6.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.4L TBI (L19) (VIN: N) 89 TRUCKS - A058

VIN N / RPO L19: Chevrolet 454 cu in (7.4L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.4L TBI (L19) (VIN: N) 90 TRUCKS LIGHT DUTY E// NS - A058

VIN N / RPO L19: Chevrolet 454 cu in (7.4L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.4L TBI (L19) (VIN: N) 91 TRUCKS LIGHT DUTY EMISSIONS - A058

VIN N / RPO L19: Chevrolet 454 cu in (7.4L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI - (LB4) - (VIN: Z) - 88 CARS - A068

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI - (LB4) - (VIN: Z) - 89,90 CARS - A084

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1988 5.0 V8 TBI LO3 - A041 / A83 / A090

VIN engine code not specified / RPO LO3: 5.0L V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1989-92 5.0 V8 TBI (VIN: E) L03 ('F' body) - A041 / A83 / A090

VIN E / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application. F-body: Camaro / Firebird platform.

### 1989-90 5.0 V8 TBI (VIN: E) L03 ('B' body) - A041 / A83 / A090

VIN E / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application. B-body: GM full-size rear-wheel-drive platform.

### 1989-90 5.7 V8 TBI (VIN: 7) L05 ('B' body) - A041 / A83 / A090

VIN 7 / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application. B-body: GM full-size rear-wheel-drive platform.

### 1982 5.0 V8 CFI (VIN: 7) LU5 - A001 / A062

VIN 7 / RPO LU5: Chevrolet 305 cu in (5.0L) V8, Cross-Fire fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1982 5.7 V8 CFI (VIN: 8) L83 - A001 / A062

VIN 8 / RPO L83: Chevrolet 350 cu in (5.7L) V8, Cross-Fire fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1982-86 1.8 L4 TBI (VIN: O) LH8 - A001 / A062

VIN O / RPO LH8: 1.8L L4, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1982-86 2.5 L4 TBI (VIN: R) LR8 - A001 / A062

VIN R / RPO LR8: 2.5L L4, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1982-86 2.5 L4 TBI (VIN: U) L68 - A001 / A062

VIN U / RPO L68: 2.5L L4, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1982-86 2.5 L4 TBI (VIN: 2) LQ9 - A001 / A062

VIN 2 / RPO LQ9: 2.5L L4, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1985-86 2.5 L4 TBI (VIN: E) LN8 - A001 / A062

VIN E / RPO LN8: 2.5L L4, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1983 5.0 V8 CFI (VIN: S) LU5 - A001 / A062

VIN S / RPO LU5: Chevrolet 305 cu in (5.0L) V8, Cross-Fire fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1985 4.3 V6 TBI (VIN: Z) LB4 - A063

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1985 5.0 V8 CFI (VIN: 5) LB9 - A063

VIN 5 / RPO LB9: 5.0L V8 fuel injection; inherited CFI / LB9 listing needs verification. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1983-85 5.7 V8 CFI (VIN: 8) L83 - A063

VIN 8 / RPO L83: Chevrolet 350 cu in (5.7L) V8, Cross-Fire fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 90 C/K TRUCK - A104 16144288

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 91 S/T TRUCK W/MANUAL TRANSMISSION - A104 16144288

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 91 C,K,G,M,L TRUCK W/MANUAL TRANSMIS - A104 16144288

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 90 M/L/G - A104 16144288

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 90 S/T TRUCK W/MANUAL TRANSMISSION - A104 16144288

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 92 C,K,S,T,M,L,G TRUCK - A104 16144288

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L TBI (LB4) (VIN: Z) 93 C,K TRUCK - A104 16144288

VIN Z / RPO LB4: Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.1L TBI (LG6) (VIN: D) 91 U VAN - A136

VIN D / RPO LG6: 3.1L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.1L TBI (LG6) (VIN: D) 92 U VAN - A136

VIN D / RPO LG6: 3.1L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.1L TBI (LG6) (VIN: D) 93 U VAN - A136

VIN D / RPO LG6: 3.1L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.1L TBI (LG6) (VIN: D) 94 1,2,3U VAN - A136

VIN D / RPO LG6: 3.1L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.1L TBI (LG6) (VIN: D) 95 1,2,3U VAN - A136

VIN D / RPO LG6: 3.1L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 6.0L TBI (LS0) (VIN: P) 91 - A137

VIN P / RPO LS0: 6.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.0L TBI (LR0) (VIN: M) 91 - A137

VIN M / RPO LR0: 7.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 6.0L TBI (LS0) (VIN: P) 92 GMT530 TRUCK - A137

VIN P / RPO LS0: 6.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.0L TBI (LR0) (VIN: M) 92 GMT530 TRUCK - A137

VIN M / RPO LR0: 7.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 6.0L TBI (LS0) (VIN: P) 93 GMT530 TRUCK - A137

VIN P / RPO LS0: 6.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.0L TBI (LR0) (VIN: M) 93 GMT530 TRUCK - A137

VIN M / RPO LR0: 7.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 6.0L TBI (LS0) (VIN: P) 94 GMT530 TRUCK - A137

VIN P / RPO LS0: 6.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.0L TBI (LR0) (VIN: M) 94 GMT530 TRUCK - A137

VIN M / RPO LR0: 7.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 6.0L TBI (LS0) (VIN: P) 95 GMT530 TRUCK - A137

VIN P / RPO LS0: 6.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 7.0L TBI (LR0) (VIN: M) 95 GMT530 TRUCK - A137

VIN M / RPO LR0: 7.0L, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L TBI L03 (VIN: H) 92 C,K,G - A179 / A195

VIN H / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI L05 (VIN: K) 92 C,K,G,R,V - A179 / A195

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L TBI L03 (VIN: H) 93 C,K - A179 / A195

VIN H / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI L05 (VIN: K) 93 C,K,P - A179 / A195

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L TBI L03 (VIN: H) 94 C,K - A179 / A195

VIN H / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI L05 (VIN: K) 94 C,K,P - A179 / A195

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L TBI L03 (VIN: H) 95 C,K - A179 / A195

VIN H / RPO L03: Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI L05 (VIN: K) 95 C,K,P - A179 / A195

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L TBI L05 (VIN: K) 92 CNG COMPRESSED NATURAL GAS G VAN & C/K TRUCK - A179 / A195

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1986-88 2.8 V6 MPFI (VIN: 9) L44

VIN 9 / RPO L44: 2.8L V6, multiport fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1985 2.8 litre MPI

VIN engine code not specified: 2.8L, multiport fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1986 2.8 litre MPI

VIN engine code not specified: 2.8L, multiport fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1985 5.0 V8 PFI (VIN: F) LB9

VIN F / RPO LB9: Chevrolet 305 cu in (5.0L) V8, tuned-port fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1985 5.7 V8 PFI (VIN: 8) L98

VIN 8 / RPO L98: Chevrolet 350 cu in (5.7L) V8, tuned-port fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1986-89 5.0 V8 PFI (VIN: F) LB9 - A028 / A059

VIN F / RPO LB9: Chevrolet 305 cu in (5.0L) V8, tuned-port fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1986-89 5.7 V8 PFI (VIN: 8) L98 - A028 / A059

VIN 8 / RPO L98: Chevrolet 350 cu in (5.7L) V8, tuned-port fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1986-88 3.8 SFI (VIN: 3) LG3 - A003 / A008

VIN 3 / RPO LG3: 3.8L, sequential fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1986-91 3.8 SFI (VIN: 7) LC2 - A003 / A008

VIN 7 / RPO LC2: Buick 231 cu in (3.8L) turbocharged V6, sequential fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 1986-87 3.8 SFI (VIN: B) LG2 - A003 / A008

VIN B / RPO LG2: 3.8L, sequential fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (LV2) - (VIN: Y) - 84 - A006 / A007

VIN Y / RPO LV2: Oldsmobile 307 cu in (5.0L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (L69) - (VIN: G) - 84 - A006 / A007

VIN G / RPO L69: Chevrolet 305 cu in (5.0L) High Output V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (LG4) - (VIN: H) - 84 - A006 / A007

VIN H / RPO LG4: Chevrolet 305 cu in (5.0L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (LG8) - (VIN: 9) - 84 - A006 / A007

VIN 9 / RPO LG8: Oldsmobile 307 cu in (5.0L) High Output V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (LM1) - (VIN: 6) - 84 - A006 / A007

VIN 6 / RPO LM1: Chevrolet 350 cu in (5.7L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application. The inherited listing contains a displacement or cylinder-count inconsistency; verify the factory application.

### 5.0L V8 CLCC (LV2) - (VIN: Y) - 85, 86, 87 - A006 / A007

VIN Y / RPO LV2: Oldsmobile 307 cu in (5.0L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (LG8) - (VIN: 9) - 85 - A006 / A007

VIN 9 / RPO LG8: Oldsmobile 307 cu in (5.0L) High Output V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (L69) - (VIN: G) - 85 - A006 / A007

VIN G / RPO L69: Chevrolet 305 cu in (5.0L) High Output V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (LG4) - (VIN: H) - 85, 86, 87 - A006 / A007

VIN H / RPO LG4: Chevrolet 305 cu in (5.0L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L V8 CLCC (LM1) - (VIN: 6) - 85, 86, 87, 88 - A006 / A007

VIN 6 / RPO LM1: Chevrolet 350 cu in (5.7L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application. The inherited listing contains a displacement or cylinder-count inconsistency; verify the factory application.

### 4.3L V8 CLCC (LB1) - (VIN: N) - 85, 86 - A006 / A007

VIN N / RPO LB1: 4.3L V8, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application. The inherited listing contains a displacement or cylinder-count inconsistency; verify the factory application.

### 5.0L V8 CLCC (LF3) - (VIN: H) - 85, 86 - A006 / A007

VIN H / RPO LF3: Chevrolet 305 cu in (5.0L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.7L V8 CLCC (LS9) - (VIN: L) - 85, 86 - A006 / A007

VIN L / RPO LS9: Chevrolet 350 cu in (5.7L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.0l CLCC (LK9) - (VIN: E) - 84 85 - A005 / A012 / A018 / A019 / A066

VIN E / RPO LK9: 3.0L, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.8l V6 CLCC (LD5) - (VIN: A) - 84, 85, 86, 87 - A005 / A012 / A018 / A019 / A066

VIN A / RPO LD5: 3.8L V6, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.1l V6 CLCC (LC4) - (VIN: 4) - 84, 85 - A005 / A012 / A018 / A019 / A066

VIN 4 / RPO LC4: 4.1L V6, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 4.3L V6 CLCC (LS5) - (VIN: S) - 85, 86 - A005 / A012 / A018 / A019 / A066

VIN S / RPO LS5: 4.3L V6, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 3.8l CLCC V6 (LC3) - (VIN: 9) - 84 - A005 / A012 / A018 / A019 / A066

VIN 9 / RPO LC3: 3.8L V6, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8 CARB (LE2) - (VIN: X) - 84, 85 - A005 / A012 / A018 / A019 / A066

VIN X / RPO LE2: 2.8L, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8 CARB (LC1) - (VIN: 1) - 84 - A005 / A012 / A018 / A019 / A066

VIN 1 / RPO LC1: 2.8L, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8 CARB (LH7) - (VIN: Z) - 84 - A005 / A012 / A018 / A019 / A066

VIN Z / RPO LH7: 2.8L, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8 CARB (LL1) - (VIN: L) - 84 - A005 / A012 / A018 / A019 / A066

VIN L / RPO LL1: 2.8L, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8 CARB (LR2) - (VIN: B) - 84, 85 - A005 / A012 / A018 / A019 / A066

VIN B / RPO LR2: 2.8L, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 2.8l CARB CHEVY - (LE2) - (VIN: X) - 86 - A005 / A012 / A018 / A019 / A066

VIN X / RPO LE2: 2.8L, computer-controlled carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0l V8 CLCC (L69) - (VIN: G) - 86, 87, 88 - A005 / A012 / A018 / A019 / A066

VIN G / RPO L69: Chevrolet 305 cu in (5.0L) High Output V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### 5.0L V8 CLCC (LG4) - (VIN: H) - 88 - A005 / A012 / A018 / A019 / A066

VIN H / RPO LG4: Chevrolet 305 cu in (5.0L) V8, computer-controlled four-barrel carburetor. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### GMC G2500 Vandura TBI / 700R4 - A179

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### GMC C1500 2WD TBI / 700R4 - A058

VIN K / RPO L05: Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1227747, 1228062

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1227170

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1228746

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1225550, 1225570, 1225610

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Holden Commodore VN / VP - confirm installed ECM

VIN engine code not specified: Holden Commodore VN / VP; engine and VIN code not specified in the reference. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - CLCC 1984 truck

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - CLCC 1984 car, 1985, 1986

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1985 2.8 litre MPI

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1986 2.8 litre MPI

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1226870

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1227165

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1227148

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 1226026

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

### Manual ECM selection - 16144288

VIN engine code not specified: Multiple engine applications; confirm the installed ECM, PROM and engine. VIN is character 8; RPO is GM's engine option code. Codes depend on year/application.

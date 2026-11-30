# Config receive-wiring notice

The orange notice above the adapter list updates with the draft application.
It shows the saved UART sampling setting (4800 by default, or 2400), separately
from the ECU's 160-baud pulse-width encoding. Both FT232R D2XX and COM use the
same WinALDL-style receive sampling decoder. No transmit data is sent.

The wiring is data pin D for the two CLCC families, or E for the listed TBI/PFI
families, with ground A. The Holden connector pinout is unverified and is not
assigned a generic GM pinout. An ALDL-compatible interface or verified TTL
receive wiring is required; a bare bipolar RS-232 input is not equivalent.

GM stream headers were checked at:
https://github.com/rchipka/Arduino-ALDL-160-baud/tree/master/datastreams
The D/E family grouping also follows https://winaldl.joby.se/aldldata.htm.

- A005/A006/A007/A018/A019/A066 do not supply the full stream in normal mode;
  the notice calls for 10 kΩ between diagnostic request B and ground A.
- A012 supplies only eight words normally, versus the decoder's twenty-word
  diagnostic stream; the notice also calls for 10 kΩ B–A.
- The checked normal/open-stream definitions A001/A003/A008/A028/A030/A033/
  A035/A040/A041/A058/A059/A068/A083/A084/A090/A104/A136/A137/A179/A195 do not
  require that resistor for transmission. A003/A008 diagnostic data availability
  can differ by mode. The hybrid A028/A059 also support a different 8192-baud
  exchange; this notice and software path concern their 160-baud stream only.
- Other or ambiguous selections say the resistor requirement is unverified.
  A manual family choice alone does not identify an installed calibration.

Diagnostic mode can alter engine operation. The notice does not recommend
substituting a direct B–A short for a 10 kΩ resistor.

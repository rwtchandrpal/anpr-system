# Indian Vehicle Registration Plate Standards & Programmatic Validation of Indian Registration Numbers

Scope: India only; researched 20 Dec 2026. Primary sources used: the consolidated Central Motor Vehicles Rules (CMVR) 1989 PDF hosted by the Chhattisgarh Transport Dept (text extracted locally), MoRTH gazette notification S.O. 2339(E) of 14 July 2020 (text extracted locally from the CG Transport copy), S.O. 444(E) of 12 June 1989 as reproduced by AP Transport, and MoRTH notification PDFs/listings. Secondary sources are labelled as such. **The consolidated CMVR copy used is not current to 2026**: it predates the 2018 EV-colour rule and the 2021 BH-series rule, so later amendments come from separate notifications.

---

## Q1. Standard format and legal basis (SS DD X(XX) NNNN)

### Takeaway
The legal skeleton is: a **state/UT letter code** allotted by the Centre under MV Act s.41(6) (S.O. 444(E), 1989), followed by a **registering-authority (RTO) code number** allotted by the State, and a number of **not more than four figures**. Series letters sit between the RTO code and the number. CMVR Rule 50 governs how the mark is displayed (plate material, colours, one or two lines, English letters and Arabic numerals). Rule 51 sets minimum character sizes. No central text found fixes the series-letter count or the RTO-code length; those are state practice.

### Cited Findings
- **Legal basis of the code structure:** S.O. 444(E) of 12 June 1989 was issued under s.41(6) of the MV Act 1988. It allots each State/UT a "group of letters… to be followed by the code number of the Registering Authority to be allotted by the State Government… and not exceeding four figures to be used as registration mark." — [AP Transport, "Registration Mark for Vehicles at a Glance" (reproduces S.O. 444(E))](https://www.aptransport.org/html/pdf/the_registration_mark_for_vehicles_at_a_glance.pdf)
- **Power to prescribe display:** s.64(d) of the MV Act lets the Central Government "prescribe the manner and the form in which the registration mark… is to be displayed". Rule 50 CMVR covers the form and manner of display: sub-rule (1) for motor vehicles, (2) for motorcycles. — [Indian Kanoon / case-law summary via search](https://future.indiankanoon.org/doc/94226366/)
- **Rule 50(1), the security plate specification** (substituted by G.S.R. 221(E) of 28-3-2001, as amended by S.O. 938(E) 24-9-2001, S.O. 499(E) 9-5-2002 and S.O. 59(E) 21-1-2003, w.e.f. 1-1-2004):
  - (i) solid 1.0 mm aluminium plate conforming to DIN 1745/DIN 1783 or ISO 7591, with rounded corners (~10 mm) and an embossed border; legend and border coloured by hot stamping
  - (ii) "IND" in blue at the extreme left centre, one-fourth the size of the Rule 51 letters
  - (iii) a chromium-based hologram applied by hot stamping; "Stickers and adhesive labels are not permitted"; a permanent consecutive identification number of at least seven digits laser-branded into the reflective sheeting
  - (iv) a third registration mark: a self-destructive chromium-hologram sticker on the left-hand top of the windshield
  - (v) a non-removable/non-reusable snap lock on the rear plate
  - (vi) plate sizes: 200×100 mm for 2- and 3-wheelers; 340×200 mm or 500×120 mm for LMVs/cars; 340×200 mm for MCV/HCV/trailers; tractors 285×45 mm front and 200×100 mm rear; a 285×45 mm front plate is also permitted on motorcycles
  — [CMVR 1989 consolidated, CG Transport](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- **Rule 50(2)(d), script and colour:** "the letters of the registration mark shall be in English and the figures shall be in Arabic numerals". Colours are black on yellow for transport vehicles and black on white otherwise (substituted by G.S.R. 901(E) of 13-12-2001). — [CMVR 1989, CG Transport](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- **Rule 50(3), two-line layout:** "The registration mark shall be exhibited in two lines, the State code and registering authority code forming the first line and the rest forming the second line". The front mark may be one line. A single line is allowed where the rear has no room for two, and an LMV mark may be centred with illumination (G.S.R. 338(E), 26-3-1993). Rule 50(4) requires every vehicle except motor cabs and motor cars made after 1993 to have rear space for a two-line mark. — [CMVR 1989, CG Transport](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- **Rule 51, minimum character sizes in mm** (height / thickness / spacing; G.S.R. 338(E) 1993, item 5–6 G.S.R. 214(E) 1999):
  - motorcycles and 3-wheeled invalid carriages: rear letters 35/7/5, rear numerals 40/7/5
  - motorcycles under 70 cc: front 15/2.5/2.5
  - other motorcycles: front 30/5/5
  - three-wheelers up to 500 cc: 35/7/5
  - three-wheelers over 500 cc: 40/7/5
  - all other motor vehicles: 65/10/10
  - power tillers: front 15/2.5/2.5
  - power-tiller trailers: rear 30/5/5
  — [CMVR 1989, CG Transport](https://cgtransport.gov.in/Notification/CMVR_1989.pdf); same table on [AP Transport display rules page](https://aptransport.org/html/registration-registrationdisplay.html)
- **Hyphen on a single-line front mark:** at least 0.75 cm long and 0.25 cm thick. — [AP Transport](https://aptransport.org/html/registration-registrationdisplay.html)
- **Secondary description of the format:** four parts are commonly described: a 2-letter state code, an RTO number ("usually two digits"), 1–3 series letters (or none), and a number from 1 to 9999 written with leading zeros. Delhi omits the leading zero of the RTO number (e.g. "DL 1"). — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
- **Letters I and O:** the primary BH notification text excludes I and O from the BH suffix (see Q3). Wikipedia (secondary) says I and O are not used in series, BH or trade formats, to avoid confusion with 1 and 0. — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
- **A pending change:** a draft CMVR amendment of 2024 proposes adding a sub-rule (9) to Rule 50. Its content was not retrieved. — [India Environment Portal listing](https://indiaenvironmentportal.org.in/reports-and-documents/draft-central-motor-vehicles-amendment-rules-2024)

### Inferences
- The only central constraint on the number is "not exceeding four figures". A validator should accept 1–4 digits and normalise to 4 by left-padding with zeros. HSRP plates in practice print 4 digits.
- RTO codes are state-allotted and in practice 1–2 digits, so a validator should accept 1–2 digits (and 3 as a configurable fallback, see Gaps). Series is 0–3 letters.
- Because Rule 50(3) fixes the two-line split (State + RTO on top; series + number below), a two-line OCR result should be concatenated top-then-bottom. This also gives a structural prior: the top line holds only 3–4 characters, `[A-Z]{2}\d{1,2}`.
- Rule 50 requires English letters and Arabic numerals. Hindi or regional-script plates are therefore non-compliant, but a robust system should detect them and flag them rather than crash.

### Gaps
- I found no central rule fixing the number of series letters (1–3) or the exclusion of I and O for ordinary state series. The 1–3 figure and the I/O exclusion for ordinary series come from secondary sources only, and state practice may vary. Treat the I/O exclusion as a soft prior, not a hard reject, for non-BH plates.
- I could not verify whether any state uses 3-digit RTO codes. Wikipedia did not identify any.
- The consolidated CMVR PDF is pre-2018. The current consolidated Rule 50 text, with any 2019–2026 amendments, was not retrieved from egazette.gov.in.
- I found no official typeface/font specification for the registration characters. The only font specified is for the hot-stamped "INDIA" inscription (see Q4). The user's assumption of a "font specification" could not be confirmed.

---

## Q2. State/UT codes and their changes; RTO codes

### Takeaway
State codes come from S.O. 444(E) (1989) as amended. Verified changes:
- Chhattisgarh CG and Uttaranchal UA added in 2000; Jharkhand JH added in 2001
- Ladakh LA added by S.O. 4262(E) of 25 Nov 2019
- DN and DD merged into DD by S.O. 295(E) of 22 Jan 2020, effective 26 Jan 2020
- Telangana changed TS→TG by S.O. 1306(E) of 12 Mar 2024

Old codes (OR, UA, TS, DN) remain on vehicles registered before each change and must stay in the whitelist. RTO codes are allotted by each State, and the authoritative lists sit with state transport departments and Parivahan.

### Cited Findings
- **The original 1989 table** (S.O. 444(E), 12-6-1989, effective 1-7-1989): AN, AP, AR, AS, BR, CH, DN (Dadra & Nagar Haveli), DD (Daman & Diu), DL, GA, GJ, HR, HP, JK, KA, KL, LD, MP, MH, MN, ML, MZ, NL, OR (Orissa), PY, **PN (Punjab)**, RJ, SK, TN, TR, UP, WB.
  - CG (6A Chhattisgarh) and UA (31A Uttaranchal) were inserted by S.O. 1080(E) of 30-11-2000.
  - JH (14A Jharkhand) was inserted by S.O. 14(E) of 5-1-2001.
  — [AP Transport reproduction of S.O. 444(E)](https://www.aptransport.org/html/pdf/the_registration_mark_for_vehicles_at_a_glance.pdf)
  - Note: this AP document shows Punjab as "PN". The current code in use is PB (per Wikipedia, secondary). I did not find the amending notification.
- **Ladakh "LA":** S.O. 4262(E) of 25 Nov 2019 inserted "Ladakh LA" after serial 17. — [MoRTH PDF](https://morth.gov.in/sites/default/files/notifications_document/S.O.%204262(E)%20dated%2025%20th%20November%20Registration%20Mark%20for%20Ladakh%20LA.pdf); [Business Standard](https://www.business-standard.com/article/pti-stories/la-registration-mark-for-vehicles-in-ladakh-119120100148_1.html)
- **DN+DD merger:** S.O. 295(E) of 22 Jan 2020 (effective 26 Jan 2020) substituted "Dadra and Nagar Haveli and Daman and Diu — DD", removing DN. — [MoRTH SO 295 PDF](https://morth.gov.in/sites/default/files/notifications_document/SO%20295.pdf) (via search summary). S.O. 2339(E) of 14 July 2020 confirms the principal notification "was last amended vide S.O. 295(E), dated the 22nd January, 2020". — [S.O. 2339(E), CG Transport copy](https://cgtransport.gov.in/GadgetPDF_File/14072020_mark-compressed14-07-2020.pdf)
- **Telangana TS→TG:** S.O. 1306(E) of 12 March 2024 amends entry 29A to read "Telangana TG". — [MoRTH PDF](https://morth.gov.in/sites/default/files/notifications_document/8-SO%201306(E)%2012%20March%202024%20TG%20registration%20mark%20Telangana.pdf)
  - New registrations under TG began 15 March 2024; existing TS vehicles keep TS. — [Telangana Today](https://telanganatoday.com/tg-series-for-new-vehicle-registration-from-friday); [Siasat](https://www.siasat.com/telangana-vehicle-state-code-formally-changed-from-ts-to-tg-3027474)
  - The RTA warned owners not to alter their own plates from TS to TG. — [Telangana Today](https://telanganatoday.com/rta-warns-motorists-against-changing-ts-to-tg-registration-prefix)
- **Current list per Wikipedia (secondary):** AN, AP, AR, AS, BR, CG, CH, DD, DL, GA, GJ, HP, HR, JH, JK, KA, KL, LA, LD, MH, ML, MN, MP, MZ, NL, OD, PB, PY, RJ, SK, TG, TN, TR, UK, UP, WB.
  - OR→OD (Odisha), with OR valid until 30 Aug 2012
  - UA→UK (Uttarakhand), with UA used 2000–2007 (uncited on Wikipedia)
  - DN valid until 25 Jan 2020
  - TS used 18 Jun 2014–14 Mar 2024
  — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
- **RTO codes:** the State Government allots the registering-authority code number (S.O. 444(E) text above). Per Wikipedia (secondary), several RTOs may share a district, one RTO may use several numbers, some numbers are reserved (e.g. Meghalaya ML 01 for government vehicles), and Andhra Pradesh has moved to a common state-wide district number. — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
- **State-maintained code lists exist,** e.g. [AP Transport state codes](https://aptransport.org/html/registration-statecodes.html) and [Nagaland MVD state code page](https://webtest.nagaland.gov.in/mvd/files/scode.html).

### Inferences
- **Recommended whitelist** for validation: the current 36 codes plus legacy codes OR, UA, TS and DN, flagged as "legacy". Treat PN as a very-old legacy code if supported at all.
- An RTO-range table per state should be built as a data file (state → set of valid RTO numbers), scraped or transcribed from Parivahan or state sites. It must be versioned because states add RTOs.

### Gaps
- I did not find the official notifications for OR→OD (2012), UA→UK, or PN→PB, nor a consolidated current S.O. 444(E) table on egazette.gov.in. Treat these dates as secondary.
- I did not retrieve per-state RTO code lists from parivahan.gov.in.
- Pre-1989 formats (3-letter district codes such as "MHX 1234") could not be verified from an official source in this pass.

---

## Q3. BH (Bharat) series

### Takeaway
G.S.R. 594(E) of 26 Aug 2021 (in force 15 Sep 2021) created the BH mark, format **YY BH #### X(X)**:
- YY is the year of first registration
- #### is 0001–9999
- the suffix runs A…Z, then AA…ZZ, **excluding I and O**

The rules were amended by G.S.R. 879(E) of 14 Dec 2022 (the CMV 23rd Amendment Rules, 2022). That amendment changed eligibility, documentation and conversion, not the format.

### Cited Findings
- **The notification itself:** G.S.R. 594(E) of 26 Aug 2021 incorporated the "Bharat (BH) series" mark into the CMVR, in force from 15 Sep 2021. — [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=1749764) (search summary; the page returned 403 on fetch); [SCC Online](https://www.scconline.com/blog/post/2021/08/30/government-introduces-a-new-registration-mark-for-new-vehicles-bharat-series-bh-series-to-facilitate-seamless-transfer-of-vehicles/)
- **Format text:** the code is "BH", then 4 numerals 0001–9999, then letter(s) "A, B, C … and then AA, AB … AZ, BA, BB … to ZZ excluding 'I' & 'O'". PIB summarises it as "YY BH #### XX", with YY the year of first registration. — [Himachal Pradesh copy of notification](https://himachal.nic.in/WriteReadData/l892s/3_l892s/bh-19454493.pdf) (via search; the OCR of the notification text is garbled); [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=1749764)
  - Discrepancy: the PIB summary says the suffix runs "AA to ZZ", but the notification text includes single letters A–Z. Accept 1–2 letters.
- **Final 2022 amendment:** G.S.R. 879(E) of 14 Dec 2022 (CMV 23rd Amendment Rules 2022) tightened the working-certificate checks for private-sector employees and lets government employees qualify on a Service Certificate in addition to their ID card. — [MoRTH PDF](https://morth.gov.in/sites/default/files/notifications_document/MVL-23rd-GSR879(E)-dated-14%20Dec%202022-BH%20series.pdf) (the fetch returned only a header; content via search summaries); [SME Street](https://smestreet.in/limelight/amendments-in-rules-governing-bharat-bh-series-registration-mark-notified); [PIB 1883738](https://pib.gov.in/PressReleasePage.aspx?PRID=1883738)
- **2022 draft:** the draft (4 Oct 2022) proposed applying at the place of residence or of work, transfer of BH vehicles, and conversion of regular marks to BH on payment of tax. — [Indian Bureaucracy](https://www.indianbureaucracy.com/draft-notification-for-bh-series-amendment/)
  - Conflict: the draft's G.S.R. number is given as 762(E) in some summaries and 672(E) in others; not resolved.

### Inferences
- BH regex: `^\d{2}BH\d{4}[A-HJ-NP-Z]{1,2}$`. The year should be validated as ≥21 and ≤ the current year's two digits.
- BH reverses the token order: digits come first. A parser must try BH before the standard grammar, or the standard grammar would reject it (no state code).

### Gaps
- Eligibility details (defence personnel, Central/State govt and PSU employees, private companies with offices in ≥4 States/UTs) and tax rates (charged in multiples of two years, by price band, with a diesel surcharge and EV concession) were not verified from the primary gazette text in this pass. Those details are widely reported but unverified here.
- The plate colour for BH is assumed to follow the normal colour table (white for non-transport), since BH is for non-transport vehicles; not explicitly verified.

---

## Q4. HSRP specifications and mandate

### Takeaway
HSRP began with the Motor Vehicles (New High Security Registration Plates) Order 2001 (S.O. 814(E), 22 Aug 2001, amended by S.O. 1041(E), 16 Oct 2001), together with Rule 50. The 2018 Order (S.O. 6052(E), 6 Dec 2018) moved supply to vehicle manufacturers and dealers for vehicles made or sold from 1 April 2019. It also brought colour-coded third-registration stickers: light blue for petrol/CNG and orange for diesel, plus a 1 cm green strip for BS-VI from 2020.

### Cited Findings
- **2001 HSRP Order** (S.O. 814(E) of 22-8-2001, w.e.f. 28-9-2001 for new vehicles; existing vehicles within two years). Its specifications:
  - plates conform to Rule 50 and DIN 74069-1975 / ISO 7591-1982
  - black on yellow (transport) or black on white (others); "letters and numerals shall be embossed and hot stamped"
  - a 20×20 mm chromium-based hologram with a blue CHAKRA, top left of both plates
  - a permanent identification number of **minimum 7 digits**, laser-branded at bottom left in 2.5 mm numerals. It is preceded by two vendor letters tied to the testing agency: A–H ARAI, I–P CRRI, Q–S VRDE. Digit height is 5 mm on plates and 2.5 mm on the sticker.
  - the hot-stamping film on the characters bears the inscription "INDIA" in blue, Arial Bold size 10, at 45°
  - a third-registration sticker of 100×60 mm, inside the left windshield, showing the registering authority, registration number (10 mm letters), PIN, engine number and chassis number
  - at least two snap locks on the rear plate; fitting only at the registering authority
  — [CMVR 1989 consolidated (Annexure: HSRP Order 2001)](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- **2018 HSRP Order:** S.O. 6052(E) of 6 Dec 2018, the Motor Vehicles (High Security Registration Plates) Order, 2018. — [MoRTH "Compliance of Hon'ble Supreme Court's order"](https://morth.gov.in/sites/default/files/circulars_document/Compliance%20of%20Honourable%20supreme%20courts%20order.pdf); [Honda Cars India HSRP page (secondary)](https://www.hondacarindia.com/honda-services/important-information/hsrp-regulation)
  - Manufacturers supply HSRP with the third registration mark for vehicles made on or after 1 April 2019. — [LatestLY (secondary)](https://www.latestly.com/india/news/new-colour-coded-fuel-stickers-high-security-registration-plates-mandatory-on-all-cars-sold-from-april-2019-govt-526663.html)
  - Sources differ on whether the trigger is manufacture, sale or registration.
- **Sticker colours:** light blue for petrol/CNG and orange for diesel. — [LatestLY (secondary)](https://www.latestly.com/india/news/new-colour-coded-fuel-stickers-high-security-registration-plates-mandatory-on-all-cars-sold-from-april-2019-govt-526663.html); [Autocar India](https://www.autocarindia.com/car-news-amp/government-urges-states-to-implement-colour-coded-stickers-to-indicate-fuel-type-413276)
- **BS-VI strip (2020):** a 1 cm green strip on top of the third registration sticker for BS-VI vehicles. — [Business Today (secondary)](https://www.businesstoday.in/latest/trends/bs-vi-compliant-vehicles-to-display-green-sticker/story/406216.html); [Deccan Herald](https://www.deccanherald.com/amp/national/govt-mandates-special-sticker-on-registration-plates-of-bs-vi-vehicles-846722.html)
- **Supreme Court link:** the 2018 order followed a Supreme Court order. MoRTH dates it 13.08.2018 and Deccan Herald says 12 Aug 2018 (conflict). — [MoRTH compliance doc](https://morth.gov.in/sites/default/files/circulars_document/Compliance%20of%20Honourable%20supreme%20courts%20order.pdf)
- **Retrofit enforcement for pre-2019 vehicles** is done by states, e.g. Delhi. — [Down To Earth](https://www.downtoearth.org.in/blog/governance/high-security-number-plates-mandatory-in-delhi-why-are-they-important-75626)

### Inferences
- **For OCR:** HSRP adds non-registration text that can be mistaken for plate characters:
  - "IND" at the left
  - the chakra hologram
  - the small laser PIN at the bottom left (2 letters + ≥7 digits)
  - a faint "INDIA" pattern on the hot-stamp film

  The pipeline should mask or ignore the left strip and the small text. Height filtering helps: the PIN is 5 mm tall versus 65 mm characters.
- The HSRP colour and fixed geometry are strong detection cues. Pre-2019 and non-HSRP plates are still common, so the model must not depend on them.

### Gaps
- The "10-digit laser PIN" claim in the brief is **not verified**. The primary 2001 text says at least 7 digits plus a 2-letter vendor prefix. The 2018 Order text was not retrieved, so its exact PIN specification is unconfirmed.
- The full S.O. 6052(E) text (including sticker specifications and any change to plate material) was not read from the gazette.

---

## Q5. Plate colours and special categories

### Takeaway
The authoritative colour table is **S.O. 2339(E) of 14 July 2020**, which amends S.O. 444(E). It covers private, transport, rent-a-cab, EV, diplomatic and consular, temporary (red on yellow) and dealer/trade (white on red) plates. Military and President/Governor plates are outside these rules and were not verified from official sources.

### Cited Findings
- **S.O. 2339(E), 14 July 2020** (F. No. RT-11036/09/2020-MVL) substitutes the third proviso of para 2 of S.O. 444(E): letters and figures in reflective colours, "(a) in the case of motor vehicles temporarily registered, in red on yellow ground; (b)… in the possession of dealers, in white on a red ground". It inserts para 2A with this table (character colour / background):

  | No. | Class of vehicle | Characters | Background |
  |---|---|---|---|
  | 1 | Non-transport | Black | White |
  | 2 | Transport | Black | Yellow |
  | 3 | Transport vehicles under Rent-a-Cab | Yellow | Black |
  | 4 | Rent-a-Cab, battery operated | Black | Green |
  | 5 | Battery-operated, non-transport | White | Green |
  | 6 | Battery-operated, transport | Yellow | Green |
  | 7 | Diplomat consular / diplomatic mission | White | Deep Blue |
  | 8 | Consular post (marks with CC/UN/IOC) | Yellow | Deep Blue |
  | 9 | Home-based non-diplomatic official (marks with CD/UN/IOD) | White | Light Green |
  | 10 | Temporary registration | Red | Yellow |
  | 11 | Vehicles in possession of dealers | White | Red |

  — [S.O. 2339(E), Gazette of India Extraordinary No. 2062, 14-7-2020, CG Transport copy](https://cgtransport.gov.in/GadgetPDF_File/14072020_mark-compressed14-07-2020.pdf) (text extracted locally with pdftotext; row 4 reads "Black Green" in both extraction modes)
- **EV green plates, first notified:** G.S.R. 749(E) of 7 Aug 2018 specified yellow on green for battery-operated transport vehicles and white on green for all others. — [Lok Sabha answer / PIB via search](https://eparlib.sansad.in/bitstream/123456789/2994847/1/AU3101_KdiEuz.pdf); [Autocar Professional](https://www.autocarpro.in/news-national/green-number-plates-for-evs-get-green-signal-from-morth-40417)
- **Diplomatic marks** (CMVR Rules 76, 76-A, 76-B, 77):
  - **CD** marks: mission number + "CD" + vehicle number (head of mission's official car = 1; personal cars 1A, 1B, …)
  - **CC** for consular posts; **UN** substitutes for CD/CC for UN-notified organisations (Rule 76-A, G.S.R. 221(E) 2001)
  - **CDP/CCP** for home-based non-diplomatic staff (Rule 76-B)
  - Honorary consuls use ordinary plates, optionally with "CC (Honorary)" in white on black
  - Older Rule 77 text: CD white on deep blue, CC black on yellow, 76-B white on light green, plate 41×14 cm

  S.O. 2339(E) now gives yellow on deep blue for CC/UN/IOC. — [CMVR 1989, CG Transport](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- **Trade certificates:** CMVR Rules 34–44. The trade registration mark is referenced as "TC" (Rule 35 mentions "TCI--Trade certificate number"). — [CMVR 1989](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
  - Secondary trade-plate format: "AB 12 Z 0123 TC 0001", white on red, Z a category letter A–J, valid up to 5 years. — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
- **Temporary registration format (secondary only):** "T MMYY AA 0123 ZZ" (T, month and year of purchase, state code, number, 1–2 letters), red on yellow. — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
  - The colour is confirmed by S.O. 2339(E). The **format is not verified** from a primary source.
  - Some older secondary sources describe red temporary plates with white text, which conflicts with S.O. 2339(E). — search summary citing [Spinny blog](https://www.spinny.com/blog/wp-json/wp/v2/posts/523811)
- **Military plates (secondary only):** format "↑ 01Z 012345A":
  - ↑ is the broad arrow
  - 01 is the procurement year
  - Z is the class letter (A two-wheelers, B LMV, C light truck, D heavy truck, X combat, …)
  - 012345 is a 6-digit serial, followed by a check letter
  - white on black

  Military vehicles are registered by the Ministry of Defence, not by RTOs. — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
- **Delhi category letters (secondary only):** C cars, S two-wheelers, E (among the commercial letters), R autos/radio taxis, T city taxis, P buses, Y private taxis, N self-drive, F numbers on demand, and others. — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)
- **Drafts, not law:** a MoRTH draft proposes green-and-blue plates for hydrogen vehicles. — [Autocar Professional](https://www.autocarpro.in/news/government-proposes-green-blue-colored-registration-plates-for-hydrogen-vehicles-127226)
  - A 2026 draft CMVR amendment, G.S.R. 728(E) of 10 Aug 2026, covers temporary registration for fully built vehicles. It was pending consultation as last seen. — [Corpseed (secondary)](https://www.corpseed.com/law-update/cmvr-draft-amendment-2026-registration-permits-vehicle-forms)

### Inferences
- Plate colour is a **useful auxiliary classifier output**: private, commercial, EV, rental, temporary, dealer or diplomatic. It also selects which grammar to apply: temporary and dealer plates use different formats, and diplomatic marks start with digits.
- Under the 2020 table, yellow characters on green mean an EV transport vehicle, and white on green means a private EV. Black on green appears only for battery-operated rent-a-cab.

### Gaps
- Red plates with the national emblem for the President and Governors: **not verified**. The Wikipedia section was truncated and no official source was found.
- The military format and the Delhi category letters rely only on Wikipedia. No MoD or Delhi Transport source was found in this pass.
- Rows 8–9 of S.O. 2339(E) pair CC with the consular post and CD with home-based non-diplomatic staff. CMVR Rule 76 assigns CD to missions and CDP/CCP to non-diplomatic staff. The labels may be a drafting quirk or an extraction artefact; check the gazette image.

---

## Q6. Variations and exceptions seen in the wild

### Takeaway
Rule 50 permits two-line rear plates, one-line front plates, motorcycle fronts on the mudguard, and painted marks on transport-vehicle bodies. The law forbids non-English scripts and stickers, but these appear in practice. Delhi's category letter, legacy codes and missing or short series letters all make the middle "series" field variable, from 0 to 3 letters.

### Cited Findings
- **Permitted layouts:**
  - two lines (State+RTO / rest)
  - one-line front
  - one line where the rear lacks space
  - motorcycle front mark parallel to the handlebar or on the mudguard
  - transport vehicles: rear mark on the right side ≤1 m above ground, the mark also painted on both body sides, and inside stage carriages or on a taxi dashboard
  - trailers carry the drawing vehicle's mark on the rear right
  — [CMVR Rule 50(2)–(3)](https://cgtransport.gov.in/Notification/CMVR_1989.pdf); [Kolkata Traffic Police guidelines](https://kolkatatrafficpolice.gov.in/guidelines_for_registration_marks.html)
- **Mandatory script:** English letters and Arabic numerals (Rule 50(2)(d)). Stickers and adhesive labels are not permitted (Rule 50(1)(iii)). — [CMVR 1989](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- **Delhi** writes single-digit RTO codes without a leading zero (e.g. "DL 1"). — [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)

### Inferences
- Variable-length fields create real ambiguity. "DL3CAB1234" parses as DL / 3 / CAB / 1234. With OCR confusions, e.g. "DL3CA81234", the parse may be uncertain: is 8 a B in the series, or part of the number? Anchor parsing from both ends: the first 2 characters are the state and the last 4 are the number.
- Fancy fonts, Hindi/regional script, caste or organisation names, and stickers are illegal under Rule 50, but no official statistics on their prevalence were found.

### Gaps
- No official or peer-reviewed data on the prevalence of non-compliant plates was found in this pass.
- The pre-1989 three-letter formats remain unverified.

---

## Q7. Proposed validation and correction approach (regex + logic)

### Takeaway
1. Normalise the OCR text.
2. Try format-specific grammars in priority order: BH, standard, temporary, trade, diplomatic.
3. Use position-aware letter↔digit substitution, guided by a state-code whitelist and per-state RTO tables, to generate candidates.
4. Rank the candidates by OCR confidence and the number of edits.
5. Never "auto-correct" silently: store the raw OCR string, the corrected string and a validity flag.

### Cited Findings
- **Anchors from the rules:**
  - state code = 2 letters from a closed list (S.O. 444(E) as amended)
  - number ≤ 4 figures (S.O. 444(E))
  - BH = YY BH 0001–9999 plus a suffix A–ZZ excluding I and O (G.S.R. 594(E))
  - English letters and Arabic numerals only (Rule 50)

  — sources as cited in Q1–Q3 ([AP Transport S.O. 444(E)](https://www.aptransport.org/html/pdf/the_registration_mark_for_vehicles_at_a_glance.pdf); [PIB BH](https://pib.gov.in/PressReleasePage.aspx?PRID=1749764); [CMVR](https://cgtransport.gov.in/Notification/CMVR_1989.pdf))

### Inferences (proposed design; this is my recommendation, not an official standard)

**Normalisation:** convert to uppercase and strip spaces, hyphens, dots, "IND" at the start and non-alphanumerics. If the plate has two lines, join top and bottom.

**Regexes** (applied to the normalised string):

```
STATE = (AN|AP|AR|AS|BR|CG|CH|DD|DL|GA|GJ|HP|HR|JH|JK|KA|KL|LA|LD|MH|ML|MN|MP|MZ|NL|OD|PB|PY|RJ|SK|TG|TN|TR|UK|UP|WB|OR|UA|TS|DN)   # last four = legacy
Standard : ^(STATE)(\d{1,2})([A-Z]{0,3})(\d{1,4})$      # strict variant: series [A-HJ-NP-Z]{0,3}, number \d{4}
BH       : ^(\d{2})(BH)(\d{4})([A-HJ-NP-Z]{1,2})$
Temporary: ^T(\d{2})(\d{2})(STATE)(\d{4})([A-Z]{1,2})$    # format UNVERIFIED (Wikipedia), MMYY sanity-check
Trade    : ^(STATE)(\d{1,2})([A-J])(\d{4})TC(\d{4})$     # format UNVERIFIED (Wikipedia)
Diplomatic: ^(\d{1,3})(CD|CC|UN|CDP|CCP)(\d{1,4}[A-Z]?)$  # structure from CMVR r.76/76-A/76-B; exact digit counts unverified
Military : ^(\d{2})([A-Z])(\d{6})([A-Z])$  (after dropping the ↑ arrow)  # UNVERIFIED (Wikipedia only)
```

**Additional logic:**
1. **State whitelist and legacy flag.** If the code is TS and the vehicle is "new" (a detection date after 15 Mar 2024 does not prove this), do not reject it: old TS plates are still valid.
2. **RTO-range check per state.** Load a versioned JSON of valid RTO numbers per state (to be compiled from Parivahan and state sites). Some states use one or two digits. Delhi allows single digits without a leading zero.
3. **Position-aware correction.** In letter slots (state, series, BH suffix), map digits to look-alike letters: 0→O(or D/Q), 1→I(or L/T), 2→Z, 5→S, 8→B, 6→G, 4→A, 7→T. In digit slots (RTO, number, BH year), map the reverse: O/D/Q→0, I/L→1, Z→2, S→5, B→8, G→6. The grammar is variable-length, so:
   - fix the state as the first 2 characters and the number as the last 4
   - enumerate splits of the middle into RTO (1–2 digits) and series (0–3 letters)
   - score each candidate as the sum of OCR log-probabilities plus penalties for substitutions and legacy codes
   - for series letters, prefer I→1 / O→0 corrections only if the rest of the parse supports it, since I/O are rarely issued
4. **Temporal consistency with video.** Run a majority vote or beam-merge over per-frame reads of the same tracked plate before validation.
5. **Confidence gating.** Output VALID, CORRECTED (with the edit list), or INVALID/UNKNOWN_FORMAT, and keep the raw string for audit and evaluation. Report both exact-match accuracy and accuracy after correction.
6. **Pitfalls:**
   - variable-length series combined with 1–2 digit RTOs makes some strings parse more than one way
   - the strict "exclude I/O" rule may reject genuine legacy plates
   - regional-script plates will fail by design
   - fixing the number to 4 digits rejects older 1–3 digit plates unless left-padded
   - over-aggressive correction can turn a misread into a different but valid real number, which is a privacy and accuracy risk in a database

### Gaps
- No official machine-readable list of RTO codes was retrieved. The team will need to compile one from Parivahan or state lists.
- The temporary, trade, military and diplomatic grammars are partly unverified (see Q5). They should be configurable, not hard-coded.

---

## Q8. India-specific recognition challenges vs EU/US

### Takeaway
India has a standard on paper (Rule 50/51, HSRP), but the fleet mixes HSRP and older plates. Plates vary in layout (one or two lines, motorcycle mudguard plates, painted marks on truck bodies), in colour scheme (at least 11 legal schemes) and in character grammar (variable-length RTO and series, BH order reversal, legacy codes). Non-compliant fonts and scripts persist despite the rules.

### Cited Findings
- At least 11 legally distinct colour schemes exist. — [S.O. 2339(E)](https://cgtransport.gov.in/GadgetPDF_File/14072020_mark-compressed14-07-2020.pdf)
- Two-line versus one-line layouts are both legal, and the motorcycle front mark may be on the mudguard. — [CMVR Rule 50](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- Minimum character height is only 15 mm on the fronts of motorcycles under 70 cc and 30–35 mm on two-wheelers, versus 65 mm for cars. — [CMVR Rule 51](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)
- HSRP was mandated for new vehicles in 2001 (with implementation deadlines pushed to 2006 and beyond), and manufacturer-fitted HSRP only from 1 April 2019. The fleet therefore mixes plate types. — [CMVR (HSRP Order 2001, cl. xc)](https://cgtransport.gov.in/Notification/CMVR_1989.pdf); [LatestLY](https://www.latestly.com/india/news/new-colour-coded-fuel-stickers-high-security-registration-plates-mandatory-on-all-cars-sold-from-april-2019-govt-526663.html)
- TS and TG coexist for Telangana; OR/OD and UA/UK legacy codes exist. — [MoRTH S.O. 1306(E)](https://morth.gov.in/sites/default/files/notifications_document/8-SO%201306(E)%2012%20March%202024%20TG%20registration%20mark%20Telangana.pdf); [Wikipedia (secondary)](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)

### Inferences
Beyond the cited facts above, the following are expected challenges. They were not quantified from sources here; see the dataset and literature notes from other researchers.
- Dirt and fading, stickers or slogans on or near the plate, and illegal fancy fonts.
- Hindi or regional-script plates.
- Very small two-wheeler plates in dense heterogeneous traffic, with occlusion by other vehicles.
- Low-resolution CCTV, night glare on reflective sheeting, and motion blur.
- HSRP clutter ("IND", hologram, PIN).
- Painted, hand-lettered marks on trucks and autos.

**Design implications:**
- Train the detector on mixed two-wheeler, three-wheeler and truck data.
- Handle two-line plates, either by line segmentation or a sequence model that reads 2-D layouts.
- Add a colour or type classifier.
- Apply India-specific grammar post-processing.

### Gaps
- No official or peer-reviewed prevalence statistics on non-compliant plates or two-wheeler share were collected in this pass. Defer to the dataset and literature research notes.

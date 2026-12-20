# Security, Privacy and Indian Legal/Regulatory Considerations for a Student ANPR System

> Scope: an academic ANPR system (campus gate/parking demo) that stores plate reads, timestamps, vehicle images and has an authenticated dashboard. **This is informational research, not legal advice.** Status is as of December 2026. Where a law-firm or NGO analysis is used instead of the official gazette text, it is labelled *(secondary)*. Official MeitY PDFs (Act and Rules) returned HTTP 403 to automated fetch. Statutory wording below therefore comes from the dpdpa.com mirror *(secondary mirror of the statutory text)* and was cross-checked against law-firm summaries. The team should check key clauses against the official PDFs linked below before quoting them in a report.

---

## 1. DPDP Act 2023 and DPDP Rules 2025: status, definitions, obligations, research exemption

### Takeaway
The DPDP Act 2023 is law. The DPDP Rules 2025 were notified on 13 November 2025 (published in the Gazette on 14 November) with a phased rollout, and most substantive duties (notice, security safeguards, breach intimation, retention, data-principal rights, exemptions) start around **13 May 2027**. MeitY floated shortening that window in 2026, but I found no notified amendment. An ANPR record (plate + time + place + image) very likely counts as "personal data" when the vehicle belongs to an individual. A live gate system that makes per-vehicle decisions probably cannot rely on the research exemption. The team should design to DPDP principles now, even though the law may not yet bind a student demo.

### Cited Findings

**Enactment, notification and phased commencement**
- Parliament enacted the DPDP Act on 11 August 2023. PIB's backgrounder says the Rules were notified on **14 November 2025** after consultations that received 6,915 inputs. — [PIB Backgrounder "DPDP Rules, 2025 Notified" (17 Nov 2025)](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)
- **Date conflict:** AZB & Partners *(secondary)* gives the notification date as **13 November 2025**. Other analyses say the Rules were notified on 13 Nov and published in the Gazette on 14 Nov 2025. — [AZB & Partners](https://www.azbpartners.com/?p=87811); [Chambers *(secondary)*](https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect). The PIB backgrounder says 14 Nov. The likely reconciliation is notification dated 13 Nov and Gazette publication on 14 Nov.
- Phase I, immediate: Rules 1, 2 and 17–21. Act Sections 1(2), 2, 18–26, 35, 38–43, 44(1) and 44(3) took effect from notification. These cover the Data Protection Board, definitions, rule-making and the RTI/TRAI amendments. — [YourStory](https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months); [AZB & Partners *(secondary)*](https://www.azbpartners.com/?p=87811)
- Phase II, one year (about 13 Nov 2026): Rule 4, Consent Manager registration. — [AZB & Partners *(secondary)*](https://www.azbpartners.com/?p=87811)
- Phase III, 18 months (**13 May 2027**): Rules 3, 5–16, 22, 23. These cover notice, consent, legitimate-use standards, security safeguards, breach intimation, retention/erasure, rights, children's data and exemptions. — [AZB & Partners *(secondary)*](https://www.azbpartners.com/?p=87811); IFF also states substantive provisions take effect 14 May 2027 — [Internet Freedom Foundation](https://internetfreedom.in/who-reads-your-vehicle-record-nic-gave-us-numbers-morth-gave-us-a-generic-webpage/). Sources variously give 12, 13 or 14 May 2027 depending on the counting base. — [Chambers *(secondary)*](https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect)
- **Pending change (unconfirmed):** On 22 January 2026 MeitY proposed to industry that the 18-month window be cut to 12 months, at least for Significant Data Fiduciaries. As of the latest items found (around April 2026) this had not been notified. — [Takshashila (Jan 2026)](https://takshashila.org.in/content/blogs/20260126-meity-considers-reducing-dpdpa-compliance-timelines.html); [Storyboard18](https://www.storyboard18.com/amp/digital/meity-seeks-industry-views-on-fast-tracking-dpdp-act-rollout-proposes-12-month-compliance-timeline-88332.htm); [Mondaq/S.S. Rana *(secondary)*](https://www.mondaq.com/india/data-protection/1773554/meity-plans-to-cut-short-dpdp-compliance-timeline-and-notify-cross-border-restrictions-for-sdfs)
- Official texts: DPDP Rules 2025 PDF on [meity.gov.in](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf) and DPDP Act 2023 PDF on [meity.gov.in](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf). Both links come from the PIB backgrounder; both returned 403 to my fetcher.

**Key definitions (Section 2)**
- s.2(t): "personal data" means "any data about an individual who is identifiable by or in relation to such data". — [dpdpa.com mirror of s.2](https://www.dpdpa.com/dpdpa2023/chapter-1/section2.html)
- s.2(n): "digital personal data" means personal data in digital form. s.2(x): "processing" covers wholly or partly automated operations on digital personal data, including collection, recording and organisation. — [dpdpa.com s.2](https://www.dpdpa.com/dpdpa2023/chapter-1/section2.html)
- s.2(i): "Data Fiduciary" is anyone who "alone or in conjunction with other persons determines the purpose and means of processing". s.2(u): "personal data breach" includes any unauthorised processing or accidental disclosure, acquisition, sharing, use, alteration, destruction or loss of access that compromises confidentiality, integrity or availability. — [dpdpa.com s.2](https://www.dpdpa.com/dpdpa2023/chapter-1/section2.html)

**Scope exclusions (Section 3(c))**
- The Act does not apply to (i) personal data processed by an individual "for any personal or domestic purpose". It also does not apply to (ii) personal data made publicly available (A) by the Data Principal or (B) by a person under a legal obligation to publish it. The statutory illustration is a blogger who posts their own data on social media. — [dpdpa.com s.3](https://www.dpdpa.com/dpdpa2023/chapter-1/section3.html)
- Commentary warns that the "publicly available" exclusion has limits for AI-driven processing. — [Law School Policy Review (Jan 2026) *(secondary; not fetched in full)*](https://lawschoolpolicyreview.com/2026/01/13/publicly-available-data-under-the-dpdp-act-the-limits-of-exemptions-in-ai-driven-processing/)

**Grounds for processing (consent or Section 7 "legitimate uses")**
- Section 7 lists the legitimate uses: (a) the specified purpose for which the Data Principal voluntarily provided the data, unless they object; (b) State subsidies, benefits and licences; (c) State functions; (d) legal disclosure obligations; (e) compliance with judgments; (f) medical emergency; (g) epidemic and public health; (h) safety during a disaster or breakdown of public order; (i) employment purposes, including "safeguarding the employer from loss or liability". — [dpdpa.com s.7](https://www.dpdpa.com/dpdpa2023/chapter-2/section7.html)
- Section 7 has **no general "legitimate interest" or "premises security" ground** like GDPR Art. 6(1)(f). Clause (i) is limited to employment, and clause (h) to disasters and public-order breakdowns. — [dpdpa.com s.7](https://www.dpdpa.com/dpdpa2023/chapter-2/section7.html)
- Under the Rules, every Data Fiduciary must give a separate, clear consent notice that explains the specific purpose. — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)

**Principles and core obligations**
- PIB lists seven principles: consent and transparency, purpose limitation, data minimisation, accuracy, storage limitation, security safeguards and accountability. — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)
- Data Principals have rights to access, correction, updating and erasure, and to nominate someone. Fiduciaries must respond within **90 days** and publish a contact person (DPO or designated officer). — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)
- **Rule 6, reasonable security safeguards.** These are minimums: (a) encryption, obfuscation, masking or virtual tokens; (b) access control over computer resources; (c) "visibility on the accessing of such personal data, through appropriate logs, monitoring and review"; (d) continuity measures such as data backups; (e) **keep logs and personal data for one year** to detect and investigate unauthorised access, unless another law requires otherwise; (f) security clauses in processor contracts; (g) technical and organisational measures for effective observance. — [dpdpa.com Rule 6](https://dpdpa.com/dpdparules/rule6.html)
- **Rule 7, breach intimation.** The fiduciary must tell affected Data Principals and the Board "without delay", then send the Board a detailed report **within 72 hours** of becoming aware (extendable on written request). CERT-In's separate 6-hour reporting direction also applies. — [AZB & Partners *(secondary)*](https://www.azbpartners.com/?p=87811); messages to individuals must be in plain language and cover what happened, the likely impact, mitigation steps and a contact — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)
- **Retention.** All fiduciaries must keep personal data, traffic data and processing logs for at least one year for specified government purposes (Rule 8(3) / Seventh Schedule). Large e-commerce, gaming and social-media fiduciaries have a 3-year erasure rule with 48 hours' notice. The latter does not apply to a campus ANPR system. — [AZB & Partners *(secondary)*](https://www.azbpartners.com/?p=87811); [Legal500 search summary *(secondary)*](https://www.legal500.com/intelligence/india/privacy/a-closer-look-at-the-dpdp-rules-2025). MeitY's 2026 proposal would shorten the Rule 8(3) commencement — [Takshashila](https://takshashila.org.in/content/blogs/20260126-meity-considers-reducing-dpdpa-compliance-timelines.html).
- **Penalties.** Failure to keep reasonable security safeguards carries up to ₹250 crore. Failure to notify a breach, and breaches of children's-data duties, each carry up to ₹200 crore. Other violations carry up to ₹50 crore. The Data Protection Board is digital-first, and appeals go to TDSAT. — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)
- Children's data needs verifiable parental consent, with exceptions such as education and real-time safety. — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)

**Research exemption (Section 17(2)(b) and Rule 16)**
- Under s.17(2)(b), the Act does not apply to processing "necessary for research, archiving or statistical purposes" if three conditions hold. The data must "not [be] used to take any decision specific to a Data Principal", and processing must follow prescribed standards. — [dpdpa.com s.17](https://dpdpa.com/dpdpa2023/chapter-4/section17.html) (the page's own commentary mislabels the clause, so the statutory block was used)
- Rule 16 applies the exemption only if processing follows the standards in the **Second Schedule**. — [dpdpa.com Rule 16](https://dpdpa.com/dpdparules/rule16.html)
- **Conflict:** dpdpa.com's index describes the Second Schedule as covering standards for State processing under s.7(b) **and** s.17(2)(b). Some commentary describes it only as covering State subsidies and benefits. — [dpdpa.com Rule 16](https://dpdpa.com/dpdparules/rule16.html); see summary of conflicting commentary via [Legal500 *(secondary)*](https://www.legal500.com/intelligence/india/privacy/a-closer-look-at-the-dpdp-rules-2025)
- Commentators call the exemption narrow. It is not a general safe harbour for anything labelled "research", and most commercial research may not qualify. — [Taxmann *(secondary)*](https://www.taxmann.com/post/blog/exemptions-under-dpdp-act); [consent.in *(secondary)*](https://www.consent.in/blog/dpdp-research-exception); [BioSpectrum *(secondary)*](https://www.biospectrumindia.com/views/17/26746/can-dpdpas-research-exemption-power-private-sector-breakthroughs-.html)
- Exemptions also commence with Phase III (13 May 2027). — [Taxmann *(secondary)*](https://www.taxmann.com/post/blog/exemptions-under-dpdp-act)

### Inferences
- **Is a registration number personal data?** No Indian court or DPB decision on this was found. Reasoning from s.2(t): a plate is "data about an individual who is identifiable by or in relation to such data" whenever the registered owner is a natural person. The plate maps to the owner via VAHAN, and services sell that lookup cheaply (see Section 4). The UK ICO has long treated VRMs captured by ANPR as personal data (see Section 5). Company or government-owned vehicles may fall outside, but the driver captured in an image is still an individual.
- **Does the s.3(c)(ii) "publicly available" exclusion cover plates?** It is arguable that a plate is displayed because the law requires it. However, the ANPR operator creates *new* data that was never made public: the plate linked to a timestamp, a location, an image and a history of visits. That derived movement record should be treated as personal data. This point is unsettled. Treat it as an open legal question, not a safe harbour.
- **Who is the Data Fiduciary in a campus deployment?** The institution decides why the gate system exists and how it is used, so it is most likely the fiduciary. The student team is closer to a builder or processor. For a lab-only demo using the team's own vehicles, the team members are effectively the fiduciary.
- **Lawful ground for a campus gate.** Section 7 has no "security of premises" ground. Realistic options are: (1) **notice plus consent**, for example registering staff and student vehicles through a form with a DPDP-style notice; (2) s.7(i) employment purposes, for staff vehicles only; (3) s.7(a), voluntarily provided data, for people who register their vehicle for parking access. Visitor vehicles captured without registration are the hardest case. Signage plus minimal retention is good practice, but under DPDP signage alone is not clearly "consent". Flag this in the report as a known gap in the law.
- **Research exemption fit.** Building and evaluating a model on a curated dataset can plausibly be "research". A **live gate system that allows or denies entry, or flags a vehicle, takes "decisions specific to a Data Principal"**, so it falls outside s.17(2)(b) as written.
- **Relevance to a student project.** The substantive duties probably do not bind the team until about May 2027, and an internal academic demo is low-risk. Even so, designing to Rule 6 (encryption or masking, access control, access logs, backups, one-year log retention) and Rule 7 (a breach playbook) costs little. It also makes a strong "compliance-by-design" section in the project report.

### Gaps
- I could not retrieve the official G.S.R. number or the full Second Schedule text, because the MeitY PDFs were blocked. The team should read them directly.
- I found no notification confirming or rejecting the 2026 proposal to compress the timeline to 12 months. Check MeitY and PIB before submission.
- I found no Indian ruling or DPB order on whether vehicle registration numbers or ANPR logs are personal data.

---

## 2. IT Act 2000: Section 43A / SPDI Rules 2011 after DPDP, and Sections 43/66 offences

### Takeaway
Section 44(2) of the DPDP Act omits IT Act s.43A, the provision the SPDI Rules 2011 hang on. The better-supported reading is that s.44(2) has **not** commenced yet (it was not in the Phase I list), so s.43A and the SPDI Rules stay in force until about May 2027. One commentator disagrees. Sections 43 (civil compensation) and 66 (criminal: up to 3 years) still make unauthorised access to computer systems unlawful. That includes scraping or probing VAHAN or third-party systems without authorisation.

### Cited Findings
- DPDP s.44(2)(a): "section 43A shall be omitted" from the IT Act. s.44(2)(c) also omits s.87(2)(ob), the rule-making power behind the SPDI Rules. s.44(3) replaces RTI Act s.8(1)(j) with "(j) information which relates to personal information;". — [dpdpa.com s.44](https://www.dpdpa.com/dpdpa2023/chapter-9/section44.html)
- Only s.44(1) and s.44(3) are in the list of provisions in force from November 2025. — [YourStory](https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months)
- Chambers *(secondary)* says s.44(2) is scheduled for May 2027, and that s.43A and the rules framed under it remain in force until then. — [Chambers](https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect). **Contrary view:** a Bar & Bench viewpoint suggests notification of the Rules repealed s.43A and the SPDI Rules. — [Bar & Bench *(secondary)*](https://www.barandbench.com/view-point/meity-notifies-final-digital-personal-data-protection-rules-2025). The Chambers reading fits the official commencement list better.
- RTI amendment: PIB says the revised s.8(1)(j) reflects Puttaswamy, and that s.8(2) (public-interest override) remains operative. — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)
- IT Act s.43 is a civil provision covering acts such as accessing a computer resource without the owner's permission, with compensation as the remedy. s.66 makes the same acts an offence when done "dishonestly or fraudulently", punishable with up to **three years' imprisonment** and/or a fine. Sources disagree on the fine: ₹2 lakh vs ₹5 lakh, with ₹5 lakh likely after the 2008 amendment. — [IndiaFilings *(secondary)*](https://www.indiafilings.com/learn/offences-and-penalties-under-technology-act/); official consolidated text: [PRS India — IT Act 2000 PDF](https://PRSINDIA.org/files/bills_acts/bills_parliament/2021/IT%20Act,%202000.pdf)

### Inferences
- If the project stores staff or student passwords, then until s.44(2) commences, the institution's handling of "sensitive personal data" is technically under the SPDI Rules. Passwords are a listed SPDI category under the 2011 Rules (from background knowledge; not verified in this session). That reinforces the case for proper password hashing (Section 6).
- Writing scripts to scrape Parivahan or VAHAN, bypass its OTP or query caps, or call unofficial "RC lookup" APIs risks s.43 and s.66 exposure. It also breaches the NTR policy's access model. The team should stay well clear of this.

### Gaps
- I did not retrieve the official India Code text of ss.43 and 66, so the fine amounts are unverified. Check [indiacode.nic.in](https://www.indiacode.nic.in/).
- I did not verify the list of SPDI categories in the 2011 Rules this session.

---

## 3. Justice K.S. Puttaswamy v. Union of India (2017): the constitutional right to privacy

### Takeaway
A nine-judge Constitution Bench unanimously held on 24 August 2017 that privacy is a fundamental right under Article 21 and Part III. Any State intrusion must satisfy legality, a legitimate aim and proportionality. The test binds the State directly, not private actors. It is still the normative backdrop for surveillance technologies such as ANPR and is cited in the DPDP framework itself.

### Cited Findings
- On 24 August 2017 a nine-judge bench unanimously held privacy protected under Article 21 and the Part III freedoms. It overruled M.P. Sharma and Kharak Singh to the extent inconsistent. — [Wikipedia summary](https://en.wikipedia.com/wiki/Right_to_Privacy_verdict); [Columbia Global Freedom of Expression](https://globalfreedomofexpression.columbia.edu/cases/puttaswamy-v-india); full judgment at [Supreme Court Digital SCR](https://digiscr.sci.gov.in/admin/judgement_file/judgement_pdf/2017/volume%2010/Part%20I/justice%20k%20s%20putiaswamy%20(retd.),_union%20of%20india%20and%20ors._1700550294.pdf)
- The plurality's three-part test is (i) legality (a law exists), (ii) need (a legitimate State aim) and (iii) proportionality (a rational nexus between means and object). Privacy is fundamental but not absolute. — [Delaware Law (joint judgment copy)](https://delawarelaw.widener.edu/files/resources/indiaputtaswamy1jointjudgment2018.pdf); [Columbia GFoE](https://globalfreedomofexpression.columbia.edu/cases/puttaswamy-v-india)
- Academic analysis argues a majority endorsed a proportionality standard for future privacy challenges, though this reading is contested. — [Bhandari, Kak, Parsheera & Rahman, IndraStra/SSOAR](https://ssoar.info/ssoar/bitstream/handle/document/54766/ssoar-indrastraglobal-2017-11-bhandari_et_al-An_Analysis_of_Puttaswamy_The.pdf?sequence=1)
- PIB cites Puttaswamy as the basis for the DPDP-driven RTI amendment. — [PIB Backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)

### Inferences
- In the project report, Puttaswamy explains *why* ANPR is privacy-sensitive: aggregated location and time records reveal movement patterns. The legality, necessity and proportionality framing maps naturally onto design choices. Collect only what the gate use-case needs, keep it briefly, and restrict who can search it.
- A private campus is not "the State", so the constitutional test does not formally apply. It is still the standard ethical yardstick. A government-run college may count as "State" under Article 12, but that is not verified here.

### Gaps
- I did not verify the official SCC citation or the opinion authorship breakdown. Sources differ slightly on who wrote what.

---

## 4. Government vehicle data: VAHAN/Parivahan/NTR access, bulk data policies, third-party "RC lookup" apps, and data classification

### Takeaway
Owner identity data in VAHAN (name, address and so on) is **restricted**. It is legitimately available only to authorised categories under MoRTH's August 2025 NTR Data Sharing Policy, through MoRTH approval, contracts, CERT-In audits and Aadhaar-OTP consent. Academia gets **only aggregated or anonymised data**. Citizens can see limited non-PII details, capped at 3 queries per day with OTP. The 2019 bulk policy was scrapped in 2020. Private sharing under the 2025 policy was reportedly discontinued from 1 October 2026. Third-party lookup apps and Telegram bots expose owner data. Using them would make the project complicit in that ecosystem.

### Cited Findings
- **2019 bulk policy and its withdrawal.** In March 2019 MoRTH sold bulk VAHAN and SARATHI data, earning over ₹111 crore from more than 170 entities. The policy was scrapped in June 2020 on privacy grounds. In February 2021 the Ministry told Parliament it had no proposal to make buyers delete the data they had bought. — [Internet Freedom Foundation](https://internetfreedom.in/who-reads-your-vehicle-record-nic-gave-us-numbers-morth-gave-us-a-generic-webpage/). The Apex Committee decision to scrap was taken on 4 June 2020. — [Inc42](https://inc42.com/buzz/govt-scraps-vehicular-bulk-data-sharing-policy-will-share-analysis); [SaveOurPrivacy](https://saveourprivacy.in/blog/bulk-data-sharing-policy-scrapped-is-an-incremental-victory-that-requires-follow-up-action-saveourprivacy)
- **2025 NTR Data Sharing Policy (18 August 2025).** It covers Vahan, Sarathi, e-Challan, eDAR and FASTag data, and notes that the National Transport Repository holds personal and sensitive data. MoRTH is the primary data fiduciary, and state transport departments are co-fiduciaries. — [Khaitan & Co ERGO *(secondary)*](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf); official PDF: [MoRTH circular](https://morth.nic.in/sites/default/files/circulars_document/Data-Sharing-policy-20082025-merged.pdf)
  - Access by recipient category: law enforcement gets full access as required by law; states and UTs get their own data; **academia and research entities get "aggregated or anonymised form" only**; citizens get their own complete data. For any vehicle, citizens get "limited, non-sensitive, non-PII details", **with mobile-OTP authentication, capped at three queries per day**. Insurers, banks and HSRP vendors need a Memorandum of Data Compliance or an agreement. — [Khaitan & Co *(secondary)*](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf)
  - Personal data or PII goes to a recipient only after the data principal consents via **Aadhaar-authenticated OTP** to the registered mobile. All recipients are treated as Data Fiduciaries under DPDP. Recipients need a yearly CERT-In-empanelled security audit and access controls (secret keys, IP whitelisting, token exchange). Data must stay in India, and breaches must be reported to MoRTH, the Data Principals and the Board. — [Khaitan & Co *(secondary)*](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf)
- **Usage scale and discontinuation.** NIC's RTI reply of 16 October 2026 reports 338 private-entity credential records and 25,314 credentials issued to private entities. It reports 17,079,998 queries via private credentials between January 2024 and September 2026. NIC said private sharing "was discontinued with effect from 01.10.2026" on MoRTH's direction, with no reason given. MoRTH's own RTI reply did not mention this. — [Internet Freedom Foundation (Oct 2026)](https://internetfreedom.in/who-reads-your-vehicle-record-nic-gave-us-numbers-morth-gave-us-a-generic-webpage/). An earlier single-source report of a suspension from 1 October is consistent. — [Madhyamam](https://madhyamamonline.com/india/centres-sale-of-vehicle-data-sparks-fake-challan-scams-1573025). **No official MoRTH notice of the discontinuation was found.**
- **Leakage ecosystem.** IFF found a Play Store "Vehicle Information App" (10M+ downloads) that showed owner name, father's name, addresses, financier, insurance policy number, chassis and engine numbers. It was still live on 17 October 2026, while the official Parivahan portal masks these and requires an OTP account. A CERT-In disclosure dated 1 June 2026 concerned VAHAN records sold via Telegram. — [IFF](https://internetfreedom.in/who-reads-your-vehicle-record-nic-gave-us-numbers-morth-gave-us-a-generic-webpage/). IFF also reports that a name and home address could be obtained for under ₹2. — [IFF "Less than ₹2"](https://internetfreedom.in/less-than-2-for-your-name-and-home-address-how-vahan-and-sarathi-data-is-being-sold-online/)
- A PIL in the Delhi High Court challenges apps that reveal owner details from a registration number, and the Centre told the Court it would review the issue. — [Business Standard](https://business-standard.com/india-news/centre-assures-reviewal-of-pil-around-apps-sharing-vehicle-owners-details-124101700209_1.html); [Bar & Bench](https://barandbench.com/amp/story/news/pil-delhi-high-court-vehicle-owners-personal-info-mobile-apps)
- The News Minute counted at least 200 "vehicle info" apps on the Play Store within a fortnight. — [The News Minute](https://www.thenewsminute.com/news/govt-selling-our-vehicle-data-no-framework-protect-our-privacy-119641)

### Inferences: data classification for the project
| Tier | Example in this project | Classification and handling |
|---|---|---|
| **Publicly visible** | Plate characters as physically displayed on a vehicle at one moment | Visible to anyone, but not "free to collect and aggregate". Low sensitivity in isolation. |
| **Personal data (generated by the system)** | Plate + timestamp + camera/gate location + vehicle/driver image + visit history | Treat as personal data under DPDP s.2(t): it reveals movement patterns. Use access control, logging, retention limits and minimisation. |
| **Restricted (government-held)** | Owner name, address, phone, chassis/engine numbers, insurance and financier from VAHAN | **Out of scope.** Only authorised recipients may access it, under the NTR policy, with Aadhaar-OTP consent. Academia gets anonymised or aggregated data only. Do not scrape, and do not use third-party RC-lookup apps or APIs. |
| **Institution-held (with consent)** | Owner name, department and phone that staff or students supply when registering their vehicle with the campus | Personal data collected *by the institution* with notice and consent. This is the lawful way to link plates to people in a campus system. |

- Recommendation: build an **institution-owned whitelist** (vehicles registered voluntarily, with a notice) and match OCR output against it. Do not integrate with VAHAN. Any "lookup" feature in the dashboard should query only this local registry.

### Gaps
- I could not confirm the official MoRTH document behind the 1 October 2026 discontinuation, or whether citizen-facing limited lookups continue.
- Exactly which fields the NTR portal shows citizens as "non-PII" is not confirmed from the official PDF; the morth.nic.in circular was not fetched directly.

---

## 5. CCTV guidance in India and international ANPR good practice (UK ICO, EDPB)

### Takeaway
India has **technical and security standards** for CCTV equipment: the BIS IS 16910 series (aligned to IEC 62676), MeitY/STQC Essential Security Requirements, and compulsory BIS registration. I found **no national Indian rule on CCTV or ANPR signage or privacy notices**. The most useful privacy benchmarks are the UK ICO's ANPR guidance (DPIA, defined retention, current supplementary data) and EDPB Guidelines 3/2019 (layered signage at eye level; retention beyond about 72 hours needs justification).

### Cited Findings
**India**
- IS 16910 is a multi-part Indian Standard for video surveillance systems in security applications. Its parts cover system requirements, transmission, interfaces, application guidelines and camera image quality, and several are identical to IEC 62676. — [BIS Know Your Standards listing](https://www.services.bis.gov.in/php/BIS_2.0/bisconnect/knowyourstandards/Indian_standards/isdetails_mnd/23091); [IS 16910 Part 4:2018](https://shop.standards.ie/en-ie/standards/is-16910-part-4-2018-1169090_saig_bis_bis_2783442)
- STQC guidance covers supply-chain security and CCTV certification under MeitY's Essential Security Requirements. The gazette notification is reportedly dated 7 March 2024. Industry summaries say only STQC-certified, BIS-registered CCTV cameras may be sold, with enforcement reported from April 2025. — [STQC guidance PDF](https://stqc.gov.in/sites/default/files/2024-08/Guidance%20on%20Supply%20Chain%20Security%20Aspects%20-%20CCTV%20certification.pdf); [CMAI summary *(secondary)*](https://sites.google.com/view/cmaivideocameras/govt-policies-for-cctv)
- A CCTV advisory (undated copy hosted by AMU) warns about information leakage via CCTV, DVR and NVR devices. It refers to MeitY CCTV security guidelines and MHA model specifications. — [AMU-hosted CCTV advisory](https://digital.amu.ac.in/userguide/guide/cctv_advisory.pdf)

**UK ICO (reference point)**
- The ICO's video-surveillance guidance names ANPR as a surveillance system it covers, and it applies to **pilots and trials** as well as live systems. The ANPR section notes that ANPR can "collect and analyse large quantities of personal data in real time". Its checklist expects a DPIA covering impacts on individuals' rights, appropriate retention periods, and supplementary matching data kept "up-to-date and relevant". — [ICO ANPR guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/cctv-and-video-surveillance/guidance-on-video-surveillance-including-cctv/additional-considerations-for-technologies-other-than-cctv/automatic-number-plate-recognition-anpr) (page returned 403 to the fetcher; content taken from search-result extracts) and [ICO "What does this guidance address?"](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/cctv-and-video-surveillance/guidance-on-video-surveillance-including-cctv/what-does-this-guidance-address/)
- ICO's older 2015 CCTV code ("In the picture") stated that vehicle registration marks captured by ANPR are personal data. — [In the picture (2015) copy](https://cyps.northyorks.gov.uk/sites/default/files/Organisation%20and%20Management/Informaion%20Goveranance/3.0%20Fair%20Processing%20Notices/In%20the%20picture%20Data%20Protection%20Code%20of%20Practice.pdf) (superseded where it conflicts with the current guidance)

**EDPB (reference point)**
- EDPB Guidelines 3/2019 on processing of personal data through video devices: version 2.0 adopted 29 January 2020 (listed 30 Jan 2020), after a July 2019 consultation draft. — [EDPB page](https://www.edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-32019-processing-personal-data-through-video_en); [Final PDF](https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_201903_video_devices_en.pdf)
- Retention: the guidelines say footage should generally be erased after a few days, and the longer storage runs beyond 72 hours, the more justification is needed (para. ~119). — [Clarip *(secondary)*](https://www.clarip.com/blog/?p=1017); [Hunton *(secondary)*](https://www.hunton.com/privacy-and-cybersecurity-law-blog/edpb-adopts-guidelines-on-data-processing-through-video-devices); [mamotcv *(secondary)*](https://www.mamotcv.com/?p=2597)
- Transparency: the guidelines take a layered approach. A first-layer sign at eye level identifies the controller, the purposes and the data subjects' rights, and points to a fuller second layer. A bare "you are under video surveillance" sign is not enough. — [Mondaq *(secondary)*](https://www.mondaq.com/Article/842286); [EDPB summary](https://www.edpb.europa.eu/system/files/2026-04/summary_edpb_guidelines_201903_video_devices_en.pdf)

### Inferences
- For a campus demo, the team can adopt a **first-layer sign** at the gate: "ANPR in operation – [Institution] – purpose: vehicle access & parking management – records kept N days – contact: [designated officer] – full notice at [URL/QR]". The QR code links to a second-layer notice modelled on the DPDP Rule 3 notice content.
- Write a short **DPIA-style risk assessment** using the ICO checklist as a template. It costs little, it is academically valuable, and it shows awareness of the issues.
- Retention default: keep **full images for a short period** (say 7–30 days, or the EDPB-style few days for non-matched visitor reads). Keep the plate text or event log longer only if the use-case needs it. Rule 6(e)'s one-year retention applies to **access logs** for security investigation, not necessarily to raw images. This interpretation should be confirmed against the official Rules text.

### Gaps
- I found no Indian state-police or MHA rule on CCTV signage, and no Indian ANPR-specific privacy guidance.
- I could not fetch the full EDPB PDF, so paragraph numbers come from secondary summaries.
- I did not confirm whether the UK Surveillance Camera Code / Commissioner role still exists after 2025 legislative changes.

---

## 6. Security controls for the ANPR backend and dashboard

### Takeaway
The current baseline is the **OWASP Top 10:2025** (8th edition). Broken Access Control is #1, Security Misconfiguration has risen to #2, and there are new categories for Software Supply Chain Failures and Mishandling of Exceptional Conditions. Password storage should use **Argon2id** (minimum m=19 MiB, t=2, p=1) per OWASP. Map each DPDP Rule 6 safeguard to a concrete control: encryption or masking, RBAC, access logs kept one year, and backups.

### Cited Findings
- OWASP Top 10:2025 in order: A01 Broken Access Control; A02 Security Misconfiguration; A03 Software Supply Chain Failures; A04 Cryptographic Failures; A05 Injection; A06 Insecure Design; A07 Authentication Failures; A08 Software or Data Integrity Failures; A09 Security Logging & Alerting Failures; A10 Mishandling of Exceptional Conditions. It is described as the 8th installment. — [OWASP Top 10:2025 Introduction](https://top10.owasp.org/2025/0x00_2025-Introduction)
- Release timing: the list was announced in November 2025 at OWASP Global AppSec (Washington DC), with the write-up in preview at the time. One summary says the final version came in January 2026. The official page shows no explicit date. — [The Register (11 Nov 2025)](https://www.theregister.com/2025/11/11/new_owasp_top_ten_broken/); [Qualys (June 2026)](https://blog.qualys.com/qualys-insights/2026/06/15/what-changed-in-owasp-top-10-2025-and-recommendations-for-each-category)
- A02 Security Misconfiguration moved up from #5 in 2021 to #2. A03 expands the former "Vulnerable and Outdated Components". — [The Register](https://www.theregister.com/2025/11/11/new_owasp_top_ten_broken/); [eSecurity Planet](https://www.esecurityplanet.com/threats/news-owasp-top-10-2025/)
- OWASP password storage guidance:
  - **Argon2id** is preferred, at minimum 19 MiB memory, 2 iterations, parallelism 1, or equivalent trade-offs.
  - scrypt (N=2^17, r=8, p=1) if Argon2id is unavailable.
  - **bcrypt** for legacy systems only, with work factor ≥10 and a 72-byte input limit.
  - PBKDF2-HMAC-SHA256 with 600,000 iterations where FIPS-140 compliance is required.
  - Source: [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- DPDP Rule 6 sets the legal minimum: encryption, obfuscation, masking or tokens; access control; access logs with monitoring and review; backups; one-year log retention; processor contracts; organisational measures. — [dpdpa.com Rule 6](https://dpdpa.com/dpdparules/rule6.html)
- MoRTH's NTR policy expects data recipients to use secret keys, user-ID/password authentication, IP whitelisting and token exchange, plus yearly CERT-In-empanelled audits. This is a useful real-world benchmark for "industry-grade" controls. — [Khaitan & Co *(secondary)*](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf)
- CERT-In's separate breach-reporting window is 6 hours. — [AZB & Partners *(secondary)*](https://www.azbpartners.com/?p=87811)

### Inferences: recommended control set
These are recommendations synthesised from the findings above and standard practice. The specific OWASP cheat sheets named below were **not fetched** in this session; they are suggested reading.

| Concern (OWASP 2025 / DPDP Rule 6) | Control for a student ANPR system |
|---|---|
| A01 Broken Access Control / Rule 6(b) | **RBAC** with roles `admin` (users, retention settings), `operator` (live view, correct misreads), `viewer` (search with masked plates or limited history). Enforce checks **server-side on every endpoint**, deny by default, and add object-level checks on image IDs. |
| A07 Authentication Failures | Argon2id hashing per the parameters above. Server-side sessions in HttpOnly, Secure, SameSite cookies are simpler and safer for a single dashboard than JWTs in localStorage. If using JWTs, keep them short-lived with refresh rotation. Add login rate limiting and lockout. Optional TOTP MFA for admins is a cheap "advanced feature". |
| A05 Injection | Use an ORM or parameterised queries only. Validate OCR output against an Indian plate regex before database insertion; OCR text is untrusted input. Validate uploaded image MIME type and size. |
| A04 Cryptographic Failures / Rule 6(a) | HTTPS/TLS even on a LAN demo (self-signed or mkcert locally; Let's Encrypt if hosted). Encrypt at rest via disk or database encryption. For analytics tables, store a **keyed hash (HMAC-SHA256 with a secret pepper)** of the plate rather than plaintext. A plain hash can be brute-forced because the plate space is small. |
| A02 Security Misconfiguration | No default credentials, debug mode off, a separate least-privilege database user for the app (no DDL rights), database not exposed publicly, secrets in environment variables or a secrets manager, never committed to git. |
| A03 Supply Chain | Pin dependencies, run `pip-audit`/`npm audit` or Dependabot, and download model weights only from official sources. |
| Image storage | Store images **outside the web root**. Serve them only via an authenticated endpoint that checks role and logs access, or via short-lived signed URLs if using object storage. Use random file names, not plate-based ones. |
| A09 Logging & Alerting / Rule 6(c),(e) | **Audit log** of who searched which plate, who viewed or exported which image, and logins and failures. Make it append-only, keep it for 1 year to match Rule 6(e), and alert on bulk searches. |
| Rule 6(d) Backups | Encrypted scheduled backups; test a restore once. |
| A10 Exceptional Conditions | Fail closed: if OCR or the database fails, do not open the gate automatically. Handle camera disconnects gracefully and keep stack traces out of the UI. |
| Retention / storage limitation | A scheduled job deletes raw images after N days (for example 7–30) and unmatched visitor reads sooner. Keep aggregates such as counts per hour. Make N a configurable admin setting and document it in the notice. |
| Minimisation / bystanders | Crop and store only the plate region plus a low-resolution context frame. Auto-blur faces and pedestrians in stored context images, for example with a face detector. |
| Breach readiness / Rule 7 | A one-page incident playbook: contain, assess, notify the designated officer, and draft notices covering what, impact, steps and contact. This mirrors the 72-hour Board report requirement. |

### Gaps
- I did not fetch the OWASP Session Management, JWT, Authorization, SQL Injection Prevention or Logging cheat sheets this session. The rows above that rely on them are recommendations, not sourced findings.
- I did not verify whether the OWASP ASVS has a 2025/2026 version (ASVS 5.0). It would be a better checklist than the Top 10 for a verification chapter.

---

## 7. Responsible data collection for building the team's own Indian plate dataset

### Takeaway
Data captured on campus should be collected with written institutional permission, gate signage and a stated purpose. Store it securely and keep it only as long as needed. Before any public release, it should be anonymised, with faces blurred and plates possibly synthetically altered. The research exemption is narrow and not yet in force, so the team should not rely on it as a blanket justification.

### Cited Findings
- The ICO applies its surveillance guidance to **pilots and trials** because personal data is still processed. — [ICO "What does this guidance address?"](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/cctv-and-video-surveillance/guidance-on-video-surveillance-including-cctv/what-does-this-guidance-address/)
- MoRTH gives academia only "aggregated or anonymised" transport data. This is a signal of how government treats researcher access to identifiable vehicle data. — [Khaitan & Co *(secondary)*](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf)
- The DPDP research exemption needs processing "necessary" for research, no decisions specific to individuals, and Second Schedule standards. It commences around May 2027. — [dpdpa.com s.17](https://dpdpa.com/dpdpa2023/chapter-4/section17.html); [dpdpa.com Rule 16](https://dpdpa.com/dpdparules/rule16.html); [Taxmann *(secondary)*](https://www.taxmann.com/post/blog/exemptions-under-dpdp-act)
- Rule 6 security safeguards (encryption or masking, access control, logs) apply to any personal data a fiduciary holds. — [dpdpa.com Rule 6](https://dpdpa.com/dpdparules/rule6.html)
- EDPB-style layered signage covers the controller, purpose, rights and a link to more information. — [Mondaq *(secondary)*](https://www.mondaq.com/Article/842286)

### Inferences: recommended protocol
1. **Written permission** from the institution (Registrar or Head of Department) and, if one exists, the **Institutional Ethics Committee**. State the purpose, camera location, duration, retention and who has access.
2. **Signage** at the capture point during collection, using the first-layer wording from Section 5, and a contact for opt-out or erasure requests.
3. **Prefer volunteers' vehicles** (team, faculty, staff who sign a consent form) for close-up and edge-case images. Use public datasets for bulk training; the dataset research note covers which ones.
4. **Minimise at capture**: point the camera at bumper height to limit faces and cabin views, and avoid residential or hostel areas.
5. **Secure storage**: one encrypted drive or private bucket with access limited to the team and no personal cloud copies. Log who accessed the raw data.
6. **Annotation hygiene**: store plate text labels in the annotation file only, not in file names.
7. **Before sharing or publishing** (GitHub, Kaggle, paper figures): blur all faces. For a public release, either blur plates and publish only crops with synthetic or perturbed characters, or publish with institutional approval and a clear licence plus takedown contact. Strip EXIF and GPS metadata.
8. **Retention**: delete raw footage at project end, or after a defined period such as 6 months after evaluation, keeping only the anonymised dataset. Record this in the project report.
9. **No VAHAN or owner lookups** at any stage (Section 4).

### Gaps
- I found no Indian institutional or UGC guidance specific to student CV dataset collection in public or semi-public spaces.
- I did not research how existing Indian plate datasets (e.g. on Kaggle or Roboflow) handled consent or licensing. That falls in the dataset-analysis research stream.

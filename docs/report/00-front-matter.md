<!--
  Front matter of the B.Tech (IT) project report (GBPUAT, TIT-495 A).
  Pages: cover, certificate and table of contents are unnumbered;
  acknowledgement (i), abstract (ii), list of figures (iii), abbreviations (iv).
  Every <PLACEHOLDER> must be filled before printing. See docs/report/README.md.
-->

<div align="center">

# AUTOMATIC NUMBER PLATE RECOGNITION SYSTEM FOR VEHICLE IDENTIFICATION USING OPTICAL CHARACTER RECOGNITION

**(Project Code: TIT-495 A)**

A Project Report<br/>
Submitted in the partial fulfilment of the Requirements for the award of Degree of

**BACHELOR OF TECHNOLOGY**<br/>
IN<br/>
**INFORMATION TECHNOLOGY**

**SUBMITTED BY:**

| | |
|---|---|
| &lt;STUDENT 1 NAME&gt; (&lt;ID NO&gt;) | &lt;STUDENT 2 NAME&gt; (&lt;ID NO&gt;) |
| &lt;STUDENT 3 NAME&gt; (&lt;ID NO&gt;) | &lt;STUDENT 4 NAME&gt; (&lt;ID NO&gt;) |

Under the able guidance of<br/>
**&lt;GUIDE NAME&gt;**, &lt;Designation&gt;

[UNIVERSITY LOGO HERE]

**DEPARTMENT OF INFORMATION TECHNOLOGY**<br/>
**COLLEGE OF TECHNOLOGY**<br/>
**GOVIND BALLABH PANT UNIVERSITY OF AGRICULTURE AND TECHNOLOGY,**<br/>
**PANTNAGAR - 263145 DISTRICT - UDHAM SINGH NAGAR (UTTARAKHAND)**<br/>
&lt;MONTH, YEAR&gt;

</div>

<div style="page-break-after: always;"></div>

<div align="center">

[UNIVERSITY LOGO HERE]

## CERTIFICATE

</div>

This is to certify that the project work entitled **“Automatic Number Plate Recognition System for Vehicle Identification using Optical Character Recognition”** which is submitted by:

| Group Members | Id. No. |
|---|---|
| &lt;STUDENT 1 NAME&gt; | &lt;ID 1&gt; |
| &lt;STUDENT 2 NAME&gt; | &lt;ID 2&gt; |
| &lt;STUDENT 3 NAME&gt; | &lt;ID 3&gt; |
| &lt;STUDENT 4 NAME&gt; | &lt;ID 4&gt; |

This project is a record of student's work carried out by them in the partial fulfilment of the requirements for the award of degree of Bachelor of Technology in Information Technology, College of Technology, Govind Ballabh Pant University of Agriculture & Technology, Pantnagar.

| | |
|---|---|
| _______________________________ | _______________________________ |
| **&lt;PROJECT GUIDE NAME&gt;** | **Dr. H. L. Mandoria** |
| &lt;Designation&gt;, Department of Information Technology | Professor, Department of Information Technology |
| Project Guide | HOD, IT Department |

*[VERIFY: current HOD name before printing.]*

<div align="center">

**DEPARTMENT OF INFORMATION TECHNOLOGY**<br/>
**COLLEGE OF TECHNOLOGY**<br/>
**GOVIND BALLABH PANT UNIVERSITY OF AGRICULTURE AND TECHNOLOGY,**<br/>
**PANTNAGAR - 263145 DISTRICT - UDHAM SINGH NAGAR (UTTARAKHAND)**<br/>
&lt;MONTH, YEAR&gt;

</div>

<div style="page-break-after: always;"></div>

<div align="center">

## TABLE OF CONTENTS

</div>

| Contents | Page No. |
|---|---|
| ACKNOWLEDGEMENT | i |
| ABSTRACT | ii |
| LIST OF FIGURES | iii |
| ABBREVIATIONS | iv |
| **Chapter 1: Introduction** | 1 |
| &nbsp;&nbsp;1.1 Introduction | |
| &nbsp;&nbsp;1.2 Existing System | |
| **Chapter 2: Review of Literature** | |
| &nbsp;&nbsp;2.1 Literature Review | |
| &nbsp;&nbsp;2.2 Proposed System | |
| **Chapter 3: Problem Specification** | |
| &nbsp;&nbsp;3.1 Existing Problem | |
| &nbsp;&nbsp;3.2 Objectives of Project | |
| &nbsp;&nbsp;3.3 General Requirements | |
| **Chapter 4: Implementation** | |
| &nbsp;&nbsp;4.1 Timeline Chart | |
| &nbsp;&nbsp;4.2 System Design | |
| &nbsp;&nbsp;4.3 Use Case Design | |
| &nbsp;&nbsp;4.4 Recognition Engine, Security and Deployment | |
| **Chapter 5: Result and Discussion** | |
| &nbsp;&nbsp;5.1 Overview of Results | |
| &nbsp;&nbsp;5.2 System / Web Application Output | |
| &nbsp;&nbsp;5.3 Discussion of Results and Limitations | |
| **Chapter 6: Conclusion** | |
| &nbsp;&nbsp;6.1 Conclusion | |
| &nbsp;&nbsp;6.2 Future Scope | |
| References | |
| Appendix A: Source Code | |
| Appendix B: Abstract in Hindi | |
| Appendix C: Vitae | |

*[Page numbers are filled in after the final Word layout.]*

<div style="page-break-after: always;"></div>

<div align="center">

## ACKNOWLEDGEMENT

</div>

We express our sincere gratitude to our project guide, **&lt;GUIDE NAME&gt;**, &lt;Designation&gt;, Department of Information Technology, for the guidance, encouragement and technical direction provided throughout the project *“Automatic Number Plate Recognition System for Vehicle Identification using Optical Character Recognition”* (TIT-495 A). The guide's advice on defining a realistic scope, on measuring accuracy fairly and on treating vehicle data responsibly shaped both the system and this report.

We are thankful to **Dr. Lokesh Varshney**, Dean, College of Technology, and to **Dr. H. L. Mandoria**, Head, Department of Information Technology, for providing the academic environment, laboratory facilities and support that made this work possible. *[VERIFY: current Dean and HOD.]*

We also thank the faculty members of the Department of Information Technology, **Dr. Ashok Kumar, Dr. Shri Prakash Dwivedi, Er. B. K. Pandey, Er. Sanjay Joshi, Dr. Govind Verma, Dr. Subodh Prasad** and **Er. Shikha Goswami**, and the laboratory staff of the department, for their valuable suggestions and cooperation during the course of the project. *[VERIFY: current faculty roster.]* We are grateful to the security staff of the college gate for explaining the present entry procedure. *[VERIFY: keep only if true.]*

Finally, we thank our classmates and friends for their help and feedback, and our families for their constant support and encouragement.

| Group Members | ID No. | Signature |
|---|---|---|
| &lt;Student 1&gt; | &lt;ID 1&gt; | _________________ |
| &lt;Student 2&gt; | &lt;ID 2&gt; | _________________ |
| &lt;Student 3&gt; | &lt;ID 3&gt; | _________________ |
| &lt;Student 4&gt; | &lt;ID 4&gt; | _________________ |

<div style="page-break-after: always;"></div>

<div align="center">

## ABSTRACT

</div>

Vehicle entry at the main gate of the college campus is controlled manually. The security guard admits vehicles that carry a windscreen tag and writes the number, time and destination of every untagged car in a paper register. Tagged vehicles leave no record, a tag moved to another vehicle goes unnoticed, and the register cannot be searched or summarised. Automatic number plate recognition (ANPR) could close these gaps, but off-the-shelf readers perform poorly on Indian plates because of varied fonts, two-row layouts and non-standard plates.

This project presents a Gate Vehicle Entry System that reads the number plate of an arriving vehicle from a photograph, recorded video or live camera, compares it with the list of vehicles registered by the college and advises the guard to **Allow** or **Check**. The system advises and the guard decides. An Allow is given only for an exact, confident and format-valid match with an active registered vehicle; every other case, including any internal failure, results in Check. For visitors, the plate and time are filled in automatically and the guard records only the purpose. Administrators manage registered vehicles, search entries, including misread plates, and view reports; sensitive actions are audited.

The recognition pipeline uses a YOLO-based plate detector and a compact transformer-based plate OCR model, both executed on the CPU with ONNX Runtime, followed by a rule-based Indian plate grammar that validates standard state/RTO and Bharat (BH) series formats and corrects look-alike characters by position without ever overwriting the raw read. For video, a tracker selects the best crops of each vehicle and character-level voting combines their reads into one entry per vehicle. The backend uses FastAPI and PostgreSQL, the interface React and TypeScript, with live updates through Server-Sent Events, and the whole system runs offline on one laptop.

An automated suite of 350 tests, all passing, verifies the decision rule, grammar, voting, tracking, access control and the API. A benchmark on a CPU laptop processed 24.8 to 36.9 frames per second, well above the target of 5. *[PLACEHOLDER: one sentence on recognition accuracy (baseline vs fine-tuned exact-match on the locked test set) and pilot outcome, once measured.]*

**Keywords:** Automatic Number Plate Recognition, Optical Character Recognition, YOLO, ONNX Runtime, Indian Number Plates, Plate Grammar, Multi-frame Voting, FastAPI, PostgreSQL, React, Server-Sent Events, Gate Access Control

<div style="page-break-after: always;"></div>

<div align="center">

## LIST OF FIGURES

</div>

| No. | Figure / Table Title | Page No. |
|---|---|---|
| Figure 1 | Existing Manual Gate Workflow vs. Proposed System | |
| Table 1 | Comparative Analysis — Existing Workflow vs. Proposed System | |
| Table 2 | Software, Hardware, and Technology Stack Specifications | |
| Figure 2 | Gantt Chart of Project Phases | |
| Figure 3 | High-Level System Architecture | |
| Figure 4 | Stages of the Recognition Pipeline | |
| Figure 5 | Entity-Relationship Diagram | |
| Table 3 | Database Tables, Columns, and Constraints | |
| Figure 6 | Vehicle Passage Workflow and Allow/Check Decision Flowchart | |
| Table 4 | Decision Reasons and Their Meaning | |
| Table 5 | API Route Groups | |
| Figure 7 | Project Directory Structure | |
| Figure 8 | UML Use Case Diagram | |
| Table 6 | Security Controls | |
| Figure 9 | Deployment Topology on the Guard-Cabin Laptop | |
| Table 7 | Test Cases and Results | |
| Table 8 | Processing Speed Benchmark on a CPU Laptop | |
| Table 9 | Recognition Accuracy: Pretrained Baseline vs. Fine-Tuned Models | |
| Figure 10 | Login Screen | |
| Figure 11 | Guard Screen Showing an Allow Result | |
| Figure 12 | Guard Screen Showing a Check Result with the Visitor Form | |
| Figure 13 | Admin: Registered Vehicles and CSV/Excel Import Preview | |
| Figure 14 | Admin: Entry Search and Entry Detail with Audit Trail | |
| Figure 15 | Admin: Reports Dashboard | |

<div style="page-break-after: always;"></div>

<div align="center">

## ABBREVIATIONS

</div>

| Abbreviation | Full Form |
|---|---|
| ALPR | Automatic Licence Plate Recognition |
| ANPR | Automatic Number Plate Recognition |
| API | Application Programming Interface |
| BH | Bharat (series of vehicle registration) |
| CER | Character Error Rate |
| CI | Continuous Integration |
| CLAHE | Contrast Limited Adaptive Histogram Equalisation |
| CMVR | Central Motor Vehicles Rules |
| CNN | Convolutional Neural Network |
| COT | College of Technology |
| CPU | Central Processing Unit |
| CRNN | Convolutional Recurrent Neural Network |
| CRUD | Create, Read, Update, Delete |
| CSRF | Cross-Site Request Forgery |
| CSV | Comma-Separated Values |
| CTC | Connectionist Temporal Classification |
| DB | Database |
| DPDP | Digital Personal Data Protection (Act, 2023) |
| ER | Entity-Relationship |
| fps | Frames Per Second |
| GBPUAT | Govind Ballabh Pant University of Agriculture and Technology |
| GPU | Graphics Processing Unit |
| HOD | Head of Department |
| HSRP | High Security Registration Plate |
| HTTPS | Hypertext Transfer Protocol Secure |
| IoU | Intersection over Union |
| IT | Information Technology |
| JSON | JavaScript Object Notation |
| LAN | Local Area Network |
| mAP | Mean Average Precision |
| OCR | Optical Character Recognition |
| ONNX | Open Neural Network Exchange |
| ORM | Object-Relational Mapping |
| PRD | Product Requirements Document |
| RBAC | Role-Based Access Control |
| REST | Representational State Transfer |
| ROI | Region of Interest |
| RTO | Regional Transport Office |
| RTSP | Real Time Streaming Protocol |
| SDLC | Software Development Life Cycle |
| SQL | Structured Query Language |
| SSE | Server-Sent Events |
| UI | User Interface |
| UML | Unified Modeling Language |
| UT | Union Territory |
| VAHAN | National vehicle registration database of the Ministry of Road Transport and Highways |
| YOLO | You Only Look Once (object detector family) |

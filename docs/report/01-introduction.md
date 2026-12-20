<div align="right">Chapter 1</div>

---

<div align="center">

# INTRODUCTION

</div>

## 1.1 Introduction

The movement of vehicles through the entry gate of a university campus is a routine but important security activity. At the main gate of the campus, the security guard must decide within a few seconds whether an arriving vehicle belongs to the campus community or is a visitor, and must keep a record of visitors for later reference. This work is still done by eye and by hand. As the number of vehicles grows, the manual procedure becomes slow for visitors, unreliable as a record and impossible to analyse.

**Automatic Number Plate Recognition (ANPR)**, also called Automatic Licence Plate Recognition (ALPR), is a computer vision technique that locates the number plate of a vehicle in an image and reads its characters using **Optical Character Recognition (OCR)**. ANPR differs from general-purpose OCR in three ways: the text must first be found inside a cluttered scene, the plate is often small, tilted, dirty or blurred, and the result must obey the registration format of the country. A practical ANPR system is therefore a pipeline of detection, cropping, recognition and format validation, rather than a single model.

This project, carried out in the **Department of Information Technology, College of Technology, Govind Ballabh Pant University of Agriculture and Technology (GBPUAT), Pantnagar**, applies ANPR to the campus entry gate. The resulting **Gate Vehicle Entry System** reads the number plate of each arriving car or large vehicle, checks it against the list of vehicles registered by the college and shows the guard one of two results:

- **Allow**: the plate exactly matches an active registered vehicle, and the read is confident and valid.
- **Check**: anything else, such as a visitor, an unreadable or doubtful plate, a blocked or expired registration, or an internal error.

The system **advises; the guard decides**. It never opens a barrier. Every entry is saved, so the paper register is replaced by a searchable record with reports, and for visitors the plate and time are filled in automatically while the guard adds only the purpose of the visit.

The system is built from four parts. A shared Python recognition package (`anpr_core`) detects the plate with a YOLO-based detector, reads it with a compact plate OCR model, and validates the result against an Indian plate grammar; both models run on an ordinary laptop CPU through ONNX Runtime. A FastAPI backend with a PostgreSQL database stores registered vehicles and entries, makes the Allow/Check decision and pushes live updates. A separate worker process reads a webcam, IP camera or video file, tracks each vehicle and produces exactly one entry per vehicle. A React and TypeScript web application provides the guard screen and the administrator dashboard. All parts run offline on a single laptop in the guard cabin.

The primary value of the project lies in two areas. First, it automates the complete gate process (decision, visitor entry, record keeping and reporting) rather than only demonstrating plate reading. Second, it is designed to measure its accuracy on Indian plates honestly, on a test set that is kept separate from training data and split so that no vehicle appears in both, because published ANPR accuracies are known to be inflated by data leakage. Safety is placed above convenience throughout: a wrong Allow is treated as the most serious possible error, so every doubtful case falls back to Check.

## 1.2 Existing System

At present the guard at the main gate decides on the basis of a **tag** displayed on the vehicle windscreen. The existing procedure has three branches:

1. **Tagged vehicles** are treated as registered and pass without stopping. They are not written down anywhere.
2. **Cars and large vehicles without a tag** are stopped. The guard writes the vehicle number, the time and the destination by hand in a paper register.
3. **Bikes and other two-wheelers** are neither stopped nor recorded.

This procedure has several weaknesses. Writing each visitor's details by hand makes vehicles wait at the gate and introduces writing mistakes. The register exists only on paper, so finding a particular vehicle means turning pages, and no one can easily answer questions such as how many visitors arrived last week or which hours are busiest. Tagged vehicles leave no record of when they entered. Most importantly, a tag only shows that *a* tag exists: a tag moved to another vehicle, or a copied tag, goes unnoticed because the plate itself is never checked.

Commercial ANPR products exist, but they are costly, usually depend on cloud services or vendor hardware, and are mostly tuned for plate formats of other countries. Published studies report that models trained abroad perform poorly on Indian plates, which vary in font, spacing and layout (including two-row plates on many vehicles) and include special formats such as the Bharat (BH) series introduced in 2021. Sending plate images to an external service would also raise privacy concerns, since a plate, a time and an image together are personal data under India's Digital Personal Data Protection (DPDP) Act, 2023.

As illustrated in Figure 1, the proposed system keeps the guard in charge but replaces the tag check and the paper register with a plate check and a digital record.

```mermaid
flowchart LR
    subgraph EX[Existing manual workflow]
        direction TB
        A1[Vehicle arrives] --> B1{Tag on<br/>windscreen?}
        B1 -->|yes| C1[Pass, no record]
        B1 -->|no, car| D1[Guard stops vehicle]
        D1 --> E1[Writes number, time,<br/>destination on paper]
        B1 -->|bike| F1[Pass, no record]
    end
    subgraph PR[Proposed system]
        direction TB
        A2[Vehicle arrives] --> B2[Camera reads plate]
        B2 --> C2{Exact, confident match<br/>with active registered vehicle?}
        C2 -->|yes| D2[Screen: ALLOW]
        C2 -->|no / unreadable / error| E2[Screen: CHECK + alert]
        E2 --> F2[Guard adds purpose<br/>or corrects plate]
        D2 --> G2[(Entry saved:<br/>searchable, reports)]
        F2 --> G2
    end
    EX ~~~ PR
```

<div align="center"><b>Figure 1: Existing Manual Gate Workflow vs. Proposed System</b></div>

In the existing workflow, the decision depends on a tag and only untagged cars are recorded, on paper. In the proposed system, the decision depends on the plate itself, every car or large vehicle that is let in leaves a saved digital entry, and the guard's effort is reduced to adding the purpose of a visit or correcting a misread plate.

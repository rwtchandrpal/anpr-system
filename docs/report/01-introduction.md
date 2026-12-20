<div align="right">Chapter 1</div>

---

<div align="center">

# INTRODUCTION

</div>

## 1.1 Introduction

At the main gate of the campus, the security guard must decide within a few seconds whether an arriving vehicle belongs to the campus community or is a visitor, and must keep a record of visitors. This is still done by eye and by hand, which is slow for visitors, unreliable as a record and impossible to analyse.

**Automatic Number Plate Recognition (ANPR)**, also called Automatic Licence Plate Recognition (ALPR), is a computer vision technique that locates the number plate of a vehicle in an image and reads its characters using **Optical Character Recognition (OCR)**. Unlike general-purpose OCR, the plate must first be found in a cluttered scene, is often small, tilted or blurred, and must obey the country's registration format, so a practical ANPR system is a pipeline of detection, cropping, recognition and format validation.

This project, carried out in the **Department of Information Technology, College of Technology, Govind Ballabh Pant University of Agriculture and Technology (GBPUAT), Pantnagar**, applies ANPR to the campus entry gate. The resulting **Gate Vehicle Entry System** reads the number plate of each arriving car or large vehicle, checks it against the list of vehicles registered by the college and shows the guard one of two results:

- **Allow**: the plate exactly matches an active registered vehicle, and the read is confident and valid.
- **Check**: anything else, such as a visitor, an unreadable or doubtful plate, a blocked or expired registration, or an internal error.

The system **advises; the guard decides**; it never opens a barrier. Every entry is saved, replacing the paper register with a searchable record, and for visitors the guard adds only the purpose of the visit.

The system has four parts: a Python recognition package (`anpr_core`) with a YOLO-based detector, a compact plate OCR model and an Indian plate grammar, running on a laptop CPU through ONNX Runtime; a FastAPI backend with PostgreSQL that makes the Allow/Check decision; a worker that reads a camera or video file and produces one entry per vehicle; and a React web application for the guard and the administrator. All parts run offline on one laptop in the guard cabin.

The project automates the complete gate process (decision, visitor entry, records and reports), not only plate reading, and measures accuracy honestly on a test set that shares no vehicle with the training data. Safety comes first: a wrong Allow is the most serious error, so every doubtful case falls back to Check.

## 1.2 Existing System

At present the guard at the main gate decides on the basis of a **tag** displayed on the vehicle windscreen. The existing procedure has three branches:

1. **Tagged vehicles** are treated as registered and pass without stopping. They are not written down anywhere.
2. **Cars and large vehicles without a tag** are stopped. The guard writes the vehicle number, the time and the destination by hand in a paper register.
3. **Bikes and other two-wheelers** are neither stopped nor recorded.

Handwriting makes vehicles wait and introduces mistakes; the paper register cannot be searched or summarised; and tagged vehicles leave no record. Most importantly, a tag only shows that *a* tag exists: a moved or copied tag goes unnoticed because the plate itself is never checked.

Commercial ANPR products are costly, often cloud-based and tuned for other countries' plates. Models trained abroad perform poorly on Indian plates, which vary in font and layout (including two-row plates) and include the Bharat (BH) series introduced in 2021. Sending plate images outside would also raise privacy concerns under India's Digital Personal Data Protection (DPDP) Act, 2023.

As illustrated in Figure 1, the proposed system keeps the guard in charge but replaces the tag check and the paper register with a plate check and a digital record.

![Existing manual gate workflow vs. proposed system](figures/fig1.png)

<div align="center"><b>Figure 1: Existing Manual Gate Workflow vs. Proposed System</b></div>

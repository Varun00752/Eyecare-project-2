# Viva Q&A and Report Outline (for the student)

## Likely viva questions
1. **Why transfer learning?** The dataset is small (about 3,600 images). Pretrained ImageNet features train faster and generalize better than a CNN built from scratch.
2. **Why EfficientNet-B0?** Good accuracy for its size, trains on free GPUs, and is easy to serve in Flask.
3. **Why quadratic weighted kappa instead of accuracy?** DR grades are ordered, so predicting 4 for a true 0 is worse than predicting 1. QWK penalizes bigger errors more, and it handles class imbalance better.
4. **How did you handle class imbalance?** Class weights during training and augmentation.
5. **What is preprocessing doing?** Cropping black borders, resizing, and CLAHE to improve local contrast so lesions such as microaneurysms and exudates are clearer.
6. **What is Grad-CAM?** It uses gradients flowing into the last convolutional layer to highlight image regions that influenced the prediction. It improves trust and explainability.
7. **Is this a diagnosis?** No. It is a screening aid and always shows a disclaimer.
8. **How is patient data protected?** Hashed passwords, role-based access, patients can only view their own scans, uploads are renamed and validated.
9. **Limitations?** Dataset bias, one imaging device type, weak Mild/Severe recall, no clinical validation, sample prices only.
10. **Future scope?** Mobile app, real hospital APIs, EyePACS-scale training, DR lesion segmentation, teleconsultation.

## Report outline
1. Abstract
2. Introduction and problem statement (diabetic retinopathy burden in India)
3. Literature survey (3-5 papers on DR deep learning)
4. Objectives and scope
5. System requirements (software and hardware)
6. System design: architecture, ER diagram, use-case diagram, data flow diagrams
7. Implementation: dataset, preprocessing, model, training, web app modules
8. Results: metrics table, confusion matrix, sample outputs with Grad-CAM, app screenshots
9. Testing: test cases table
10. Limitations and future scope
11. Conclusion
12. References (APTOS 2019, EfficientNet paper, Grad-CAM paper)

## Demo script (5 minutes)
1. Landing page -> register as patient.
2. Upload a fundus image -> show grade, confidence, heatmap, advice.
3. Download the PDF report.
4. Compare cataract prices across hospitals -> book an appointment.
5. Log in as hospital -> accept the appointment.
6. Log in as admin -> show stats and hospital approval.

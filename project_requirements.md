# Product Requirements Document (PRD)
## AdCraft Studio — AI-Powered Advertisement Generator for Stationery Companies

**Version:** 1.0  
**Date:** 2026-03-23  
**Status:** Draft  

---

## 1. Overview

AdCraft Studio is a web-based application designed for a stationery dealing company. It allows users to upload a product image and automatically generate a professional, creative advertisement image using an AI agent. The AI understands the product from the image, preserves it accurately in the final output, and places it against an AI-generated creative background that enhances the product's visual appeal without distorting or altering the product itself.

---

## 2. Goals & Objectives

- Enable non-designers at the stationery company to create professional ad creatives in minutes.
- Ensure the product in the uploaded image is represented faithfully (same shape, color, details) in the generated ad.
- Allow AI to generate creative, contextually relevant backgrounds suited to stationery products (e.g., desk setups, writing scenes, school/office environments).
- Produce output images ready for use in social media, print, and digital marketing.

---

## 3. Target Users

- Marketing team members of the stationery company.
- Store managers or sales staff who need quick ad creatives.
- No design experience required from users.

---

## 4. Core User Flow

1. User opens the web application.
2. User uploads a product image (e.g., a pen, notebook, stapler, etc.).
3. User optionally provides a text prompt or selects an ad style/context (e.g., "back to school", "office professional", "luxury gifting").
4. User clicks "Generate Advertisement".
5. The AI agent analyzes the uploaded image to understand the product.
6. The AI generates a creative background and composes the product into a professional advertisement layout.
7. The final ad image is displayed to the user.
8. User can download the image or regenerate with different styles.

---

## 5. Functional Requirements

### 5.1 Image Upload
- FR-01: The system must accept image uploads in JPG, PNG, and WEBP formats.
- FR-02: Maximum file size for upload must be 10MB.
- FR-03: The system must display a preview of the uploaded image before generation.
- FR-04: The system must validate that the uploaded file is a valid image before processing.

### 5.2 AI Product Understanding
- FR-05: The AI agent must analyze the uploaded product image to identify the product type, color, shape, and key visual details.
- FR-06: The AI agent must extract and isolate the product from its background (background removal).
- FR-07: The AI must preserve the original product's appearance — color, texture, label, and form — without any modification in the final ad.

### 5.3 Advertisement Generation
- FR-08: The AI must generate a creative, contextually appropriate background for the product (e.g., a wooden desk, open notebook, scattered paper clips for a pen product).
- FR-09: The generated background must feel professional and brand-appropriate for a stationery company.
- FR-10: The product must be prominently placed and clearly highlighted in the final image — it should be the focal point.
- FR-11: The product must not be warped, distorted, recolored, or stylistically altered in the output.
- FR-12: The system must support at least 3 pre-defined ad style presets: Clean & Minimal, Bold & Vibrant, Warm & Lifestyle.
- FR-13: Users must be able to provide optional free-text input to guide the theme or context of the ad (e.g., "back to school promotion").
- FR-14: The system must generate the output image at a minimum resolution of 1024x1024 pixels.
- FR-15: The system must support generating ads in at least two aspect ratios: Square (1:1) and Landscape (16:9).

### 5.4 Output & Download
- FR-16: The generated ad must be displayed in the browser after generation.
- FR-17: The user must be able to download the generated image in PNG format.
- FR-18: The user must be able to regenerate a new variation of the ad from the same uploaded image without re-uploading.
- FR-19: The system should allow the user to generate up to 3 variations per session.

### 5.5 User Interface
- FR-20: The application must be a web-based single-page application accessible via a browser.
- FR-21: The UI must include a drag-and-drop upload zone.
- FR-22: The UI must show a loading/progress indicator during image generation.
- FR-23: The UI must display an error message if the generation fails, with an option to retry.
- FR-24: The UI must work on desktop browsers (Chrome, Firefox, Edge, Safari) at a minimum.

---

## 6. Non-Functional Requirements

- NFR-01 **Performance:** The advertisement generation process must complete within 30 seconds under normal load.
- NFR-02 **Scalability:** The system must support at least 50 concurrent users without degradation. Cloud Run instances must be configured to auto-scale based on request concurrency.
- NFR-03 **Availability:** The application must target 99.5% uptime, leveraging GCP's managed service SLAs.
- NFR-04 **Security:** Uploaded images must not be stored permanently — GCS lifecycle rules must auto-delete temporary uploads after the session (TTL: 24 hours max).
- NFR-05 **Privacy:** User-uploaded images must not be used for AI model training without explicit user consent. Vertex AI data governance settings must reflect this.
- NFR-06 **Responsiveness:** The web UI must be responsive and usable on screen widths down to 1024px.
- NFR-07 **Accessibility:** The UI must follow WCAG 2.1 AA standards for color contrast and keyboard navigation.
- NFR-08 **Cloud Compliance:** All GCP resources must be tagged with appropriate labels (e.g., `env`, `team`, `project`) for cost tracking and governance.
- NFR-09 **Cost Control:** Cloud Run services must have concurrency and memory limits set to prevent runaway billing. Budget alerts must be configured in GCP Billing.

---

## 7. AI Agent Responsibilities

The AI agent at the core of the system must perform the following steps in a pipeline:

1. **Image Ingestion** — Receive the uploaded product image.
2. **AI Classification & Detection** — Use Gemini 2.5 Flash to classify the image (STANDALONE vs HAND-HELD) and identify the precise bounding box of ONLY the product, excluding hands, pedestals, or props.
3. **Adaptive Product Enhancement** — If the image is dull or underexposed (detected by AI), apply high-fidelity enhancement (Brightness, Contrast, Sharpness, Color) using Pillow to reach "advertisement quality."
4. **Focused Background Removal** — Crop to the AI-detected box and run `rembg` to isolate the product cleanly.
5. **Creative Context Generation** — Based on the product and style, generate a professional background using Imagen 3 with lighting-aware prompts (key lights, rim lights, specular highlights).
6. **Advanced Composition** — Composite the enhanced product onto the background with contact shadows, surface reflections, and environmental hue matching (preserving product brightness).
7. **Output Delivery** — Return the high-quality final advertisement image.

---

## 8. Tech Stack — GCP Environment

All infrastructure must be provisioned and hosted on **Google Cloud Platform (GCP)**. No third-party cloud providers (AWS, Azure) should be used.

### 8.1 Application Layer

| Layer | GCP Service / Technology |
|---|---|
| Frontend Hosting | **Firebase Hosting** or **Cloud Run** (containerized Next.js / React) |
| Backend / API | **Cloud Run** (containerized Python FastAPI or Node.js Express) |
| Background Removal | **rembg** (open-source, deployed as a Cloud Run microservice) |
| Image Compositing | **Pillow** (Python) running inside Cloud Run |

### 8.2 AI & ML Layer

| Capability | GCP Service |
|---|---|
| Vision / Product Understanding | **Vertex AI — Gemini 1.5 Pro Vision** (analyze uploaded product image) |
| Image Generation (background) | **Vertex AI — Imagen 3** (generate creative background scenes) |
| Orchestration / AI Agent | **Vertex AI Agent Builder** or custom agent logic in Cloud Run |

### 8.3 Storage Layer

| Purpose | GCP Service |
|---|---|
| Uploaded product images (temporary) | **Cloud Storage (GCS)** — with lifecycle policy to auto-delete after session |
| Generated advertisement images | **Cloud Storage (GCS)** — signed URLs for secure download |
| Session metadata (if needed) | **Firestore** (NoSQL) or **Cloud Memorystore (Redis)** |

### 8.4 Networking & Security

| Concern | GCP Service |
|---|---|
| API Gateway / Routing | **Cloud Endpoints** or **API Gateway** |
| Load Balancing | **Cloud Load Balancing** (HTTP/S) |
| CDN for static assets | **Cloud CDN** |
| DDoS & WAF protection | **Cloud Armor** |
| Secret management (API keys) | **Secret Manager** |
| SSL / HTTPS | Managed via **Google-managed SSL certificates** |

### 8.5 Observability & Operations

| Concern | GCP Service |
|---|---|
| Logging | **Cloud Logging (Stackdriver)** |
| Monitoring & Alerts | **Cloud Monitoring** |
| Error Tracking | **Cloud Error Reporting** |
| CI/CD Pipeline | **Cloud Build** + **Artifact Registry** (for Docker images) |
| Infrastructure as Code | **Terraform** targeting GCP provider |

### 8.6 GCP Architecture Overview

```
User Browser
     │
     ▼
Cloud Load Balancing + Cloud CDN
     │
     ├──▶ Firebase Hosting (Frontend — React/Next.js)
     │
     └──▶ Cloud Run: Backend API (FastAPI/Node.js)
               │
               ├──▶ Cloud Storage (GCS) — Image Upload / Output Storage
               │
               ├──▶ Cloud Run: Background Removal Service (rembg)
               │
               └──▶ Vertex AI
                         ├── Gemini Vision (Product Analysis)
                         └── Imagen 3 (Background Generation)
```

---

## 9. Constraints & Assumptions

- The application is intended for internal use by the stationery company's team, not a public marketplace.
- The product image uploaded must contain exactly one primary product per generation request.
- The AI-generated background must not include any competitor brand names, logos, or trademarked imagery.
- Internet connectivity is required (no offline mode).
- The initial version (v1.0) does not require user authentication, but this should be planned for v1.1.
- **All infrastructure must be hosted exclusively on Google Cloud Platform (GCP).** No AWS, Azure, or other third-party cloud services are permitted.
- A GCP project must be provisioned prior to development, with Vertex AI API, Cloud Run, Cloud Storage, and Cloud Build APIs enabled.
- All services must be deployed within a single GCP region initially (recommended: `asia-south1` — Mumbai, for lowest latency from India).
- IAM roles and service accounts must follow the principle of least privilege.

---

## 10. Out of Scope (v1.0)

- Adding text overlays, promotional copy, or pricing inside the generated ad (planned for v1.1).
- Bulk generation (multiple products at once).
- Video advertisement generation.
- Brand kit integration (custom fonts, brand colors).
- User account management and history.
- Mobile app (iOS/Android).

---

## 11. Success Metrics

- Time to generate an ad: ≤ 30 seconds.
- User satisfaction score (internal survey): ≥ 4/5.
- Product accuracy (product not distorted in output): ≥ 95% of generations.
- Adoption: Team uses the tool for ≥ 80% of product ad creatives within 3 months of launch.

---

## 12. Open Questions

- Q1: Should the system support adding a company logo or watermark to the final output?
- Q2: What is the maximum number of product images a user should be able to store per session?
- Q3: Should generated images be logged for quality review by an admin?
- Q4: Is there a need for an approval/review step before the ad is "published" or downloaded?
- Q5: Should the system provide ad copy suggestions (headline, tagline) alongside the image?

---

*End of Document*

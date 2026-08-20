# KitchenShare.

**A Community-Driven NoSQL Culinary Repository**

---

### Subject  
**Advanced Web Application Development**

### Project Proposal  
*"Empowering Home Chefs through Scalable NoSQL Architectures"*

---

### Prepared By:
- Sareen Fatima (232201061)  
- Farkhanda Moqim (232201092)  
- Laraib Ejaz (232201098)  

### Submitted To:
**Sir Hussain Gillani**  
_Department of Computer Science_

---

**Submission Date:** January 2026

<div style="page-break-after: always;"></div>

<!-- ================= PROPOSAL CONTENT ================= -->

# Executive Summary

**KitchenShare** is a specialized web-based ecosystem designed to bridge the gap between traditional recipe archiving and modern social connectivity. Unlike static recipe blogs, KitchenShare provides an interactive "Chef’s Workspace" where users can document complex culinary methods using a dynamic UI. By leveraging a **NoSQL (MongoDB)** backend, the platform ensures that recipe data—which is inherently non-uniform—is stored and retrieved with maximum efficiency.

# Problem Statement

The current digital landscape for cooking enthusiasts is fragmented:

- **Data Rigidity:** Existing platforms use rigid SQL structures that struggle with varying ingredient counts and step-by-step instructions.
- **Lack of Social Utility:** Traditional sites are "read-only," offering little room for community peer-review or chef-to-follower engagement.
- **Media Management:** High-quality culinary content requires seamless image handling and persistent storage, often missing in lightweight apps.

# Technical Architecture & Stack

The application follows a **Model-View-Controller (MVC)** pattern optimized for cloud deployment.

- **Backend Framework:** Python Flask
- **Database Layer:** MongoDB Atlas (NoSQL)
- **Frontend Suite:** HTML5, CSS3 (Glassmorphism), Vanilla JavaScript
- **Security:** Werkzeug for password hashing and secure file handling

# Key Functional Modules

## Dynamic Ingredient Management
A JavaScript-driven engine allows users to add or remove ingredient rows dynamically. This ensures the UI remains clean while accommodating recipes of any complexity.

## Interaction Layer
- **Follow System:** Establishes a social graph between users and their favorite creators.  
- **Save & Like Logic:** Implements an asynchronous save feature that populates a user's personal digital cookbook.  
- **Community Reviews:** Dedicated feedback module for users to share results and tips.

# System Data Model

The NoSQL schema is optimized for "Read-Heavy" operations, ensuring recipes load instantly:

```json
{
  "_id": "ObjectId",
  "title": "Saffron Risotto",
  "cuisine": "Italian",
  "author": "Sareen_F",
  "image_url": "recipe_1704123.jpg",
  "ingredients": [
    "200g Arborio Rice",
    "1g Saffron threads",
    "500ml Vegetable stock"
  ],
  "description": "Step 1: Toast the rice... Step 2: Add stock slowly...",
  "liked_by": ["Farkhanda_M", "Laraib_E"],
  "comments": [
    {
      "user": "Laraib_E",
      "text": "The saffron ratio was perfect!",
      "timestamp": "2026-01-01"
    }
  ]
}
````

# Project Timeline & Roadmap

1. **Phase 1:** Core Authentication & Database Connectivity.
2. **Phase 2:** Recipe CRUD with Image Handling.
3. **Phase 3:** Social Interactions (Likes, Comments, Following).
4. **Phase 4:** UI/UX Polishing and Final Deployment.

# Conclusion

KitchenShare represents a significant step forward in culinary data management. By prioritizing the home chef’s user experience and backing it with a scalable NoSQL infrastructure, the platform offers a professional-grade solution for preserving and sharing global food heritage.

# BriefReady – Example Client Requests

This file contains three sample client messages for testing and demonstrating BriefReady.

Use each message as the original client request. Do not edit the wording between test runs.

## 1. Best Case – College Library Management System

Hi, we are looking to develop a Library Management System for our college. We currently have around 2,000 students and 50 staff members, and we want to replace our manual library management process with a web-based application.

The system should have three types of users: Admin, Librarian, and Student. Students should be able to register using their college email, admission number, phone number, and password. They should also be able to log in, reset forgotten passwords through email verification, update their profiles, search for books by title, author, ISBN, or category, check availability, reserve books, and view their borrowing history.

Our librarians need to issue books, accept returned books, manage reservations, check overdue books, and record fine payments. Each student should be allowed to borrow a maximum of five books at a time for 14 days, while staff members can borrow up to ten books. If a book is returned late, the fine should be ₹5 per day. Fine payments will only be collected at the library counter.

The administrator should be able to manage student and staff accounts, add and update books, manage book categories, track available copies, and generate reports. Every book record should include its title, author, ISBN, publisher, publication year, category, and shelf number. We also need a dashboard showing the total number of books, available books, borrowed books, overdue books, reservations, and outstanding fines. Monthly reports for borrowing, returns, overdue books, and fine collections should be downloadable as PDF and CSV files.

Students should receive email notifications when a book is reserved, becomes available, is issued, or is approaching its return date. Overdue reminders should also be sent by email. We already have a college SMTP account that can be used for these notifications.

For the technology, we prefer React.js with Vite and Tailwind CSS for the frontend, Python Flask for the backend, and MySQL 8.0 for the database. We want REST APIs for communication between the frontend and backend. Authentication should use Flask sessions, and passwords must be securely hashed. The application should also include role-based access, server-side input validation, CSRF protection, and HTTPS.

We have approximately 2,000 students and 50 staff members, and expect up to 200 users to access the system simultaneously. Search results should display 20 records per page. The application must work on desktop, tablet, and mobile browsers, including the latest versions of Chrome, Firefox, and Edge. We do not need separate Android or iOS applications.

We have decided to host the application on Render as a single full-stack web service, with a managed MySQL 8.0 database. The production environment should use Ubuntu 24.04. We need a health-check endpoint at /api/health, daily database backups at 2:00 AM UTC, and backup retention for 30 days in a private cloud storage bucket. We have selected Amazon S3 as the cloud storage provider for storing these database backups.

Our college will provide the existing student and staff records and the initial book catalogue in CSV format, along with the SMTP credentials. The administrator will create staff accounts manually and provide each staff member with their login credentials.

The total budget for this project is ₹80,000, and we need the completed application within 60 calendar days from the project start date. We expect the final delivery to include the complete source code, database schema, API documentation, automated tests, deployment configuration, user guide, and the deployed application URL.

Initially, this system will be used only by our college. We do not need multi-college support.

**Previously observed result:** 57 Confirmed, 0 Unclear, 0 Missing, 0 vague terms (100%). Results may vary if the analysis model or application changes.

---

## 2. Mid Case – College Event Management System

Hi, our college wants to develop an Event Management System to make it easier to organize technical events, workshops, cultural programs, and other college activities.

Students should be able to create accounts, log in, view upcoming events, register for events, and check their registration status. We also want students to receive notifications about events they have registered for.

There should be an admin section where staff can create events, update event details, manage registrations, and view the list of participants. Each event should have a name, description, date, venue, and registration details. We would also like an option to upload event posters.

Some events may have limited seats, so the system should prevent registrations once the available seats are filled. Students should be able to cancel their registrations if they cannot attend.

We would prefer React for the frontend and Python for the backend. A database should be used to store student information, event details, and registrations. We are open to suggestions about which database would be suitable.

The system should be easy to use on mobile phones and computers. It would be useful if the admin could download participant lists and generate basic event reports.

We expect around 1,000 students to use the platform, especially during major college events. We want the application to be secure and reasonably fast.

We are planning to host the system online, but we have not finalized the hosting provider or deployment architecture yet. We also need to discuss the project budget and delivery timeline with the development team.

We would like the first version to be ready before our next college festival. Please suggest any additional features that would make the platform more useful.

---

## 3. Bad Case – Banking Management System

Hi, we need a banking system for our company. It should be modern, attractive, very fast, secure, and easy for everyone to use.

Customers should be able to create accounts and manage their money. They should also be able to transfer money, check balances, and see transaction history. We want all banking features to be available, but the system should also be very simple.

The application should work completely offline, but customers must also be able to access their accounts and transfer money from anywhere in real time through the internet.

We want the frontend to be built using only HTML and CSS, but it must also support dynamic dashboards, live transactions, user authentication, and database operations. We do not want a backend server, but all customer information and transactions must be stored securely in a central database.

The system should support millions of customers and thousands of transactions every second. However, we only want to host it on a basic shared hosting plan because we do not want to spend much money.

All users should be able to access every feature, but sensitive banking information must only be visible to authorized users. We need strong security, but customers should not have to go through complicated login or verification steps.

We want notifications through email, SMS, WhatsApp, and mobile apps. The system should also automatically detect suspicious transactions and block them immediately, without affecting normal transactions.

We need an admin dashboard with all reports and complete control over the system. Reports should be available in every format. The design should look professional, similar to popular banking applications, but we have not decided on any specific design.

We need the entire project completed as soon as possible, with no additional costs. Please use the latest technologies and make sure everything works perfectly. We have not finalized the budget, hosting provider, database, or exact delivery date.

---

## Suggested presentation order

1. **Best:** Demonstrates extraction of clearly specified requirements.
2. **Mid:** Demonstrates identification of unclear and missing requirements.
3. **Bad:** Demonstrates handling of vague wording, contradictions, and missing information.

Run each message as a separate analysis. Keep the original text unchanged and present the actual analysis results rather than expecting a predetermined score.

# CYBERSHIELD
### Cybercrime Reporting, Fraud Detection and Intrusion Monitoring System

**Project Type:** Backend Development  
**Domain:** Cybersecurity  
**Language:** Python  
**Framework:** FastAPI  
**Database:** MySQL  
**ORM:** SQLAlchemy  
**API Testing:** Postman  
**API Documentation:** Swagger UI  

---

## 1. Project Overview

CyberShield is a backend-based cybersecurity monitoring and fraud detection system developed using Python and FastAPI.

The system aims to identify suspicious activities, monitor potential cyber threats, detect fraudulent transactions and provide a platform for reporting cybercrime incidents.

It provides multiple security-related services through REST APIs and stores relevant information in a centralized MySQL database.

The project is developed using a modular architecture, allowing different team members to develop individual functionalities independently.

## 2. Project Objectives

- Identify potentially suspicious URLs.
- Monitor repeated failed login attempts.
- Detect suspicious IP address activities.
- Analyse potentially fraudulent transactions.
- Provide a platform for reporting cybercrime.
- Monitor and manage security incidents.
- Screen uploaded files for suspicious characteristics.
- Maintain security records and alerts in a centralized database.

## 3. Key Features and Modules

| No. | Module | Functionality |
|---|---|---|
| 1 | Authentication | User registration, login and authentication |
| 2 | Fraud Reports | Submit and manage cybercrime complaints |
| 3 | URL Detection | Analyse URLs and calculate suspiciousness scores |
| 4 | Login Monitoring | Track failed login attempts and generate alerts |
| 5 | IP Monitoring | Monitor and flag suspicious IP addresses |
| 6 | Transaction Fraud | Analyse transactions using fraud detection rules |
| 7 | Incident Management | Create, assign and manage security incidents |
| 8 | File Screening | Validate uploaded files and screen for suspicious characteristics |

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| MySQL | Centralized database |
| SQLAlchemy | Database operations and ORM |
| Pydantic | Request and response validation |
| PyMySQL | MySQL database connectivity |
| JWT | Token-based authentication |
| bcrypt | Password hashing |
| Postman | API testing |
| Swagger UI | API documentation |
| Git and GitHub | Version control and collaboration |
| Tailscale | Private network connectivity for shared database access |

## 5. Project Directory Structure

```text
CyberShield/
│
├── main.py
├── database.py
├── security.py
├── config.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
├── README.md
│
├── modules/
│   ├── __init__.py
│   ├── authentication.py
│   ├── fraud_reports.py
│   ├── url_detection.py
│   ├── login_monitoring.py
│   ├── ip_monitoring.py
│   ├── transaction_fraud.py
│   ├── incident_management.py
│   └── file_screening.py
│
├── tests/
│
└── uploads/
    └── .gitkeep
```

### Main File Responsibilities

- **main.py:** Creates the FastAPI application and registers all module routers.
- **database.py:** Manages the shared SQLAlchemy database engine, sessions and Base class.
- **security.py:** Contains shared password hashing, verification and JWT utilities.
- **config.py:** Loads application configuration and environment variables.
- **requirements.txt:** Lists the Python dependencies.
- **.env:** Stores private database credentials and application secrets.
- **.env.example:** Provides a template for environment configuration.
- **modules/:** Contains the individual application modules.
- **tests/:** Contains automated tests.
- **uploads/:** Stores uploaded files when applicable.

## 6. Installation and Setup

### Prerequisites

- Python installed on your system.
- Git installed.
- Access to the CyberShield GitHub repository.
- Tailscale installed and access to the team's private network.
- Access to the shared MySQL database.

**Note:** Individual developers do not need to install MySQL Server or MySQL Workbench on their laptops. The project uses a shared MySQL database hosted by the team leader.

### Step 1: Clone the Repository

```bash
git clone https://github.com/Nilambika-Dudhani/cyber_shield.git
cd cyber_shield
```

### Step 2: Create a Virtual Environment

```bash
python -m venv myenv
```

### Step 3: Activate the Virtual Environment

For Windows:

```bash
myenv\Scripts\activate
```

### Step 4: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Create a `.env` file in the root project directory.

Use `.env.example` as the template.

```env
DATABASE_URL=mysql+pymysql://cybershield_team:YOUR_PASSWORD@100.96.216.97:3306/cybershield

SECRET_KEY=YOUR_PRIVATE_SECRET_KEY
```

Replace the placeholders with the credentials provided privately by the team leader.

**Important:**
- Never upload `.env` to GitHub.
- Never share database credentials publicly.
- Each developer must create their own local `.env` file.
- Keep the JWT secret private.

### Step 6: Connect to the Shared Database

1. Open Tailscale.
2. Sign in using the invited team account.
3. Connect to the CyberShield private network.
4. Ensure the team leader's database-hosting laptop is online.
5. Use the shared database configuration provided by the team leader.

Shared database details:

| Configuration | Value |
|---|---|
| Database | cybershield |
| Database Host | 100.96.216.97 |
| Port | 3306 |
| Database User | cybershield_team |

The database password must be obtained privately from the team leader.

### Step 7: Run the Application

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

### Step 8: Access API Documentation

Open the following address in your browser:

```text
http://127.0.0.1:8001/docs
```

Swagger UI provides access to the registered API endpoints for testing and documentation.

## 7. Team Development and Responsibilities

The project follows a modular development approach.

Each developer is responsible for implementing the assigned module files.

| Developer | Assigned Modules |
|---|---|
| Team Leader | URL Detection and Login Monitoring |
| Member 1 | Authentication and Fraud Reports |
| Member 2 | IP Monitoring |
| Member 3 | Transaction Fraud, Incident Management and File Screening |

### Module Development Guidelines

Every module should contain the relevant components:

1. Required imports.
2. SQLAlchemy database models.
3. Pydantic request and response schemas.
4. APIRouter configuration.
5. Business logic functions.
6. REST API endpoints.
7. Appropriate error handling.

### Shared Development Rules

- Import the shared `Base` and `get_db` from `database.py`.
- Do not create a separate SQLAlchemy engine in individual modules.
- Use unique database table names.
- Define endpoints inside the respective module files.
- Define a separate `APIRouter` for each module.
- Do not independently modify `main.py`.
- Coordinate changes to shared configuration files with the team leader.
- Communicate dependencies between modules before integrating them.

## 8. GitHub Collaboration Workflow

The team uses GitHub branches and Pull Requests to manage development.

### Step 1: Update the Main Branch

```bash
git checkout main
git pull origin main
```

### Step 2: Create Your Assigned Branch

| Developer | Branch Name |
|---|---|
| Team Leader | leader-modules-3-4 |
| Member 1 | member1-modules-1-2 |
| Member 2 | member2-module-5 |
| Member 3 | member3-modules-6-8 |

Example:

```bash
git checkout -b member1-modules-1-2
```

### Step 3: Develop Your Assigned Modules

Work only on the files assigned to you and test your implementation.

### Step 4: Commit Your Changes

```bash
git add .
git commit -m "Implement assigned CyberShield modules"
```

### Step 5: Push Your Branch

```bash
git push -u origin YOUR_BRANCH_NAME
```

### Step 6: Create a Pull Request

1. Open the CyberShield GitHub repository.
2. Select the Pull Requests section.
3. Click New Pull Request.
4. Select your development branch as the source.
5. Select `main` as the destination.
6. Submit the Pull Request.
7. Wait for the team leader to review and merge it.

**Important:** Developers should not push directly to the main branch. Multiple commits can be pushed to the same development branch and included in one Pull Request.

## 9. Database Management

CyberShield uses one centralized MySQL database named `cybershield`.

All modules access the database through the shared SQLAlchemy configuration.

The database stores relevant information such as:

- User accounts.
- Fraud complaints.
- URL analysis records.
- Failed login attempts.
- IP monitoring records.
- Transaction analysis records.
- Security incidents.
- Uploaded file metadata and screening results.

Database models are defined within their respective modules. Tables will be initialized centrally after the module models have been imported and integrated.

Developers must coordinate database schema changes to avoid conflicts.

## 10. API Testing

Postman is used to test API requests and responses.

Swagger UI is used to view and interact with registered API endpoints.

Testing will include:

- Valid and invalid user registration.
- Login and authentication.
- Fraud complaint submission.
- Suspicious URL analysis.
- Failed login monitoring.
- IP address monitoring.
- Transaction analysis.
- Incident management.
- File upload and screening.

## 11. Security Considerations

- Passwords must be securely hashed.
- Authentication must use appropriate token validation.
- Database credentials must remain private.
- Uploaded files must be validated before processing.
- Suspicious URLs must not be automatically fetched without appropriate security controls.
- API inputs must be validated.
- Security events should be logged appropriately.
- Database access should follow the principle of least privilege.

## 12. Project Limitations

CyberShield uses rule-based detection for its initial implementation. Suspicious scores and alerts indicate potential risks and are not definitive proof of cybercrime or malware.

Advanced threat intelligence, antivirus scanning and external security integrations may be considered as future enhancements.

## 13. Future Enhancements

- Advanced fraud detection using machine learning.
- Integration with threat intelligence services.
- Real antivirus engine integration.
- Advanced security analytics.
- Automated incident notifications.
- Detailed security reporting and dashboards.

## 14. Project Repository

**GitHub:** https://github.com/Nilambika-Dudhani/cyber_shield

---

**CYBERSHIELD**

*Cybercrime Reporting, Fraud Detection and Intrusion Monitoring System*

Backend Development Project
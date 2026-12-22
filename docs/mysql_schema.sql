-- Kelasa Connect — Reference MySQL 8 Schema
-- Note: SQLAlchemy creates these automatically via db.create_all().
-- Use this file if you want to inspect or present raw SQL in your report/viva.

CREATE DATABASE IF NOT EXISTS kelasa_connect
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE kelasa_connect;

CREATE TABLE users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  phone VARCHAR(15) NOT NULL UNIQUE,
  email VARCHAR(120) UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('worker','employer','admin') NOT NULL,
  language ENUM('en','kn') NOT NULL DEFAULT 'en',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  consent_given_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_login DATETIME NULL
);

CREATE TABLE locations (
  location_id INT AUTO_INCREMENT PRIMARY KEY,
  area_name VARCHAR(100) NOT NULL,
  area_name_kn VARCHAR(100) NULL,
  taluk VARCHAR(80) NOT NULL,
  district VARCHAR(80) NOT NULL,
  latitude DECIMAL(9,6) NOT NULL,
  longitude DECIMAL(9,6) NOT NULL,
  UNIQUE KEY uq_locations_district_area (district, area_name),
  INDEX idx_locations_lat_lng (latitude, longitude)
);

CREATE TABLE skills (
  skill_id INT AUTO_INCREMENT PRIMARY KEY,
  name_en VARCHAR(50) NOT NULL UNIQUE,
  name_kn VARCHAR(50) NOT NULL,
  icon VARCHAR(40) NOT NULL DEFAULT 'wrench',
  typical_min_wage DECIMAL(8,2) NULL,
  typical_max_wage DECIMAL(8,2) NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE workers (
  worker_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  full_name VARCHAR(100) NOT NULL,
  location_id INT NOT NULL,
  max_travel_km SMALLINT NOT NULL DEFAULT 15,
  expected_daily_wage DECIMAL(8,2) NOT NULL,
  availability_status ENUM('available','busy') NOT NULL DEFAULT 'available',
  available_from DATE NULL,
  bio VARCHAR(300) NULL,
  emergency_contact_name VARCHAR(100) NULL,
  emergency_contact_phone VARCHAR(15) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE worker_skills (
  worker_id INT NOT NULL,
  skill_id INT NOT NULL,
  years_experience SMALLINT NOT NULL DEFAULT 0,
  PRIMARY KEY (worker_id, skill_id),
  FOREIGN KEY (worker_id) REFERENCES workers(worker_id) ON DELETE CASCADE,
  FOREIGN KEY (skill_id) REFERENCES skills(skill_id) ON DELETE CASCADE
);

CREATE TABLE admins (
  admin_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  full_name VARCHAR(100) NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE employers (
  employer_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  contact_name VARCHAR(100) NOT NULL,
  org_name VARCHAR(120) NULL,
  employer_type ENUM('household','contractor','business') NOT NULL DEFAULT 'household',
  location_id INT NOT NULL,
  address VARCHAR(255) NULL,
  verification_status ENUM('pending','verified','rejected') NOT NULL DEFAULT 'pending',
  verification_note VARCHAR(255) NULL,
  verified_by INT NULL,
  verified_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  FOREIGN KEY (location_id) REFERENCES locations(location_id),
  FOREIGN KEY (verified_by) REFERENCES admins(admin_id)
);

CREATE TABLE jobs (
  job_id INT AUTO_INCREMENT PRIMARY KEY,
  employer_id INT NOT NULL,
  title VARCHAR(120) NOT NULL,
  description TEXT NULL,
  location_id INT NOT NULL,
  site_address VARCHAR(255) NULL,
  daily_wage DECIMAL(8,2) NOT NULL,
  duration_days SMALLINT NOT NULL DEFAULT 1,
  start_date DATE NULL,
  workers_needed SMALLINT NOT NULL DEFAULT 1,
  workers_hired SMALLINT NOT NULL DEFAULT 0,
  status ENUM('pending_review','open','filled','closed','removed') NOT NULL DEFAULT 'pending_review',
  is_flagged BOOLEAN NOT NULL DEFAULT FALSE,
  flag_reason VARCHAR(255) NULL,
  removal_reason VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  expires_at DATE NULL,
  INDEX idx_jobs_status_location (status, location_id),
  FOREIGN KEY (employer_id) REFERENCES employers(employer_id) ON DELETE CASCADE,
  FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE job_skills (
  job_id INT NOT NULL,
  skill_id INT NOT NULL,
  PRIMARY KEY (job_id, skill_id),
  FOREIGN KEY (job_id) REFERENCES jobs(job_id) ON DELETE CASCADE,
  FOREIGN KEY (skill_id) REFERENCES skills(skill_id) ON DELETE CASCADE
);

CREATE TABLE applications (
  application_id INT AUTO_INCREMENT PRIMARY KEY,
  job_id INT NOT NULL,
  worker_id INT NOT NULL,
  initiated_by ENUM('worker','employer') NOT NULL,
  status ENUM('pending','accepted','rejected','withdrawn') NOT NULL DEFAULT 'pending',
  match_score DECIMAL(5,2) NULL,
  message VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  decided_at DATETIME NULL,
  UNIQUE KEY uq_application_job_worker (job_id, worker_id),
  INDEX idx_applications_worker (worker_id),
  INDEX idx_applications_job (job_id),
  FOREIGN KEY (job_id) REFERENCES jobs(job_id) ON DELETE CASCADE,
  FOREIGN KEY (worker_id) REFERENCES workers(worker_id) ON DELETE CASCADE
);

CREATE TABLE reviews (
  review_id INT AUTO_INCREMENT PRIMARY KEY,
  application_id INT NOT NULL,
  reviewer_user_id INT NOT NULL,
  reviewee_user_id INT NOT NULL,
  rating TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_review_app_reviewer (application_id, reviewer_user_id),
  FOREIGN KEY (application_id) REFERENCES applications(application_id) ON DELETE CASCADE,
  FOREIGN KEY (reviewer_user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  FOREIGN KEY (reviewee_user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE reports (
  report_id INT AUTO_INCREMENT PRIMARY KEY,
  reporter_user_id INT NOT NULL,
  target_user_id INT NULL,
  target_job_id INT NULL,
  reason ENUM('fake_job','asked_for_money','harassment','wrong_information','other') NOT NULL,
  details VARCHAR(500) NULL,
  status ENUM('open','under_review','resolved','dismissed') NOT NULL DEFAULT 'open',
  admin_note VARCHAR(500) NULL,
  handled_by INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  resolved_at DATETIME NULL,
  FOREIGN KEY (reporter_user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  FOREIGN KEY (target_user_id) REFERENCES users(user_id),
  FOREIGN KEY (target_job_id) REFERENCES jobs(job_id),
  FOREIGN KEY (handled_by) REFERENCES admins(admin_id)
);

CREATE TABLE activity_log (
  log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  action VARCHAR(60) NOT NULL,
  details VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_activity_action (action),
  INDEX idx_activity_created (created_at),
  FOREIGN KEY (user_id) REFERENCES users(user_id)
);

\# IoT-23 Big Data Cybersecurity Platform



\\<p align="center">   \\<img src="\[https://img.shields.io/badge/Python-3.13-blue?logo=python](https://img.shields.io/badge/Python-3.13-blue?logo=python)" alt="Python"/>   \\<img src="\[https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit)" alt="Streamlit"/>   \\<img src="\[https://img.shields.io/badge/MongoDB-Database-47A248?logo=mongodb](https://img.shields.io/badge/MongoDB-Database-47A248?logo=mongodb)" alt="MongoDB"/>   \\<img src="\[https://img.shields.io/badge/Redis-Cache-DC382D?logo=redis](https://img.shields.io/badge/Redis-Cache-DC382D?logo=redis)" alt="Redis"/>   \\<img src="\[https://img.shields.io/badge/Neo4j-Graph\_DB-008CC1?logo=neo4j](https://img.shields.io/badge/Neo4j-Graph\_DB-008CC1?logo=neo4j)" alt="Neo4j"/>   \\<img src="\[https://img.shields.io/badge/Docker-Containers-2496ED?logo=docker](https://img.shields.io/badge/Docker-Containers-2496ED?logo=docker)" alt="Docker"/> \\</p>



\\<p align="center">   \\<strong>A Big Data platform for IoT network traffic analysis and cybersecurity.\\</strong> \\</p>



\---



\## 1. Project Overview



The \*\*IoT-23 Big Data Cybersecurity Platform\*\* is an academic project designed to process, analyze, store and visualize IoT network traffic using Big Data technologies.



Based on the IoT-23 dataset, the platform explores network connections and identifies benign and malicious traffic.



It integrates several technologies to provide an environment for data processing, storage, graph analysis, machine learning and interactive visualization.



\## 2. Project Objectives



The main objectives are:



\- Analyze large volumes of IoT network traffic.

\- Identify benign and malicious network connections.

\- Explore network protocols and traffic characteristics.

\- Store and manage network traffic data.

\- Use NoSQL technologies for data management.

\- Represent relationships between devices using graph databases.

\- Apply machine learning techniques to network traffic analysis.

\- Visualize results through an interactive dashboard.



\## 3. Technologies Used



| Technology       | Purpose                                  |

| ---------------- | ---------------------------------------- |

| Python           | Data processing and analysis             |

| Pandas           | Data manipulation                        |

| Streamlit        | Interactive dashboard                    |

| Plotly           | Data visualization                       |

| MongoDB          | Network traffic document storage         |

| Redis            | Fast access to aggregated statistics     |

| Neo4j            | Graph database and relationship analysis |

| Docker           | Containerized infrastructure             |

| Machine Learning | Traffic classification and analysis      |



\## 4. Project Architecture



The platform follows a multi-component architecture:



1\. \*\*Data Source:\*\* IoT-23 network traffic dataset.

2\. \*\*Data Processing:\*\* Python scripts for data processing and analysis.

3\. \*\*Data Storage:\*\* MongoDB for network traffic records.

4\. \*\*Fast Statistics:\*\* Redis for aggregated statistics and rapid access.

5\. \*\*Graph Analysis:\*\* Neo4j for devices, captures and relationships.

6\. \*\*Machine Learning:\*\* Models for network traffic classification.

7\. \*\*Visualization:\*\* Streamlit dashboard with interactive charts.



\## 5. Dataset and Processing Results



The project uses the \*\*IoT-23 dataset\*\*, a collection of network traffic captures for IoT cybersecurity research.



\### Processing Statistics



| Metric                                  |      Result |

| --------------------------------------- | ----------: |

| Total lines scanned or analyzed         | 325,309,946 |

| MongoDB sample documents                |      93,114 |

| Malicious connections in current sample |      70,348 |

| Benign connections in current sample    |      22,766 |

| Captures represented in current sample  |          23 |



\*\*Important:\*\* The 325,309,946 figure represents the total lines scanned or analyzed across the dataset. The 93,114 documents represent the current imported MongoDB sample, not the entire dataset.



\### Traffic Distribution in the Current Sample



| Category  | Number of connections |

| --------- | --------------------: |

| Malicious |                70,348 |

| Benign    |                22,766 |

| \*\*Total\*\* |            \*\*93,114\*\* |



\## 6. Main Features



\### Data Processing



\- IoT-23 dataset exploration.

\- Network traffic processing.

\- Capture-level statistics.

\- Benign and malicious traffic analysis.



\### MongoDB



\- Storage of network traffic documents.

\- Document queries and aggregation.

\- Analysis by capture and traffic category.



\### Redis



\- Storage of aggregated statistics.

\- Fast access to traffic indicators.

\- Protocol and capture statistics.



\### Neo4j



\- Graph representation of devices.

\- Capture representation.

\- Relationships between network entities.



\### Machine Learning



\- Integration of machine learning models.

\- Network traffic classification.

\- Analysis of malicious and benign activities.



\### Streamlit Dashboard



\- Interactive monitoring interface.

\- Traffic statistics and indicators.

\- Protocol distribution charts.

\- Capture analysis.

\- Database monitoring and visualization.



\## 7. Project Structure



```text

IoT23\_BigData/

│

├── dashboard/

│   └── app.py

│

├── src/

│   ├── config.py

│   └── ...

│

├── dataset/

├── models/

├── reports/

├── figures/

├── requirements.txt

├── .gitignore

├── README.md

└── docker-compose.yml

```



\## 8. Installation and Execution



\### Prerequisites



\- Python 3.13

\- Docker Desktop

\- MongoDB

\- Git



\### Step 1: Clone the repository



```bash

git clone https://github.com/khitoushalima-boop/IoT23-BigData-Cybersecurity.git

```



```bash

cd IoT23-BigData-Cybersecurity

```



\### Step 2: Create a virtual environment



```powershell

python -m venv .venv

```



Activate it:



```powershell

.venv\\Scripts\\Activate.ps1

```



\### Step 3: Install dependencies



```powershell

pip install -r requirements.txt

```



\### Step 4: Start infrastructure services



Start Docker Desktop and run the existing Redis and Neo4j containers:



```powershell

docker start redis-iot23

docker start neo4j-iot23

```



Make sure MongoDB is also running and accessible using the connection settings configured in the application.



\### Step 5: Launch the dashboard



```powershell

python -m streamlit run dashboard/app.py

```



Open your browser:



```text

http://localhost:8501

```



\## 9. Security and Data Management



\- Database passwords must remain private.

\- Sensitive configuration files must not be committed.

\- The `.env` file must be excluded from Git.

\- Large datasets and database backups should not be uploaded unnecessarily.

\- Dataset redistribution must respect the original dataset license and terms.



\## 10. Academic Project Information



| Item                 | Description                            |

| -------------------- | -------------------------------------- |

| Project              | IoT-23 Big Data Cybersecurity Platform |

| Domain               | Big Data and Cybersecurity             |

| Dataset              | IoT-23                                 |

| Programming Language | Python                                 |

| Dashboard            | Streamlit                              |

| Databases            | MongoDB, Redis and Neo4j               |

| Infrastructure       | Docker                                 |

| Analysis             | Data Analytics and Machine Learning    |



\---



\\<p align="center">

\&#x20; \\<strong>IoT-23 Big Data Cybersecurity Platform\\</strong>

\&#x20; \\<br/>

\&#x20; Big Data Technologies • IoT Traffic Analysis • Cybersecurity

\\</p>




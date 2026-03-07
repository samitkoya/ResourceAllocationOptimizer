# 🚀 The Super Simple Guide to Putting Your Game on the Internet

Imagine you built an awesome Lego city in your bedroom. But you want all your friends around the world to play in it! To do that, we have to move your Lego city to a giant, super-fast playground in the sky called **AWS (Amazon Web Services)**.

Here is exactly how we do it, step by step!

---

## 🏗️ The 5 Magic Pieces of the Sky Playground

1.  **S3 (The Magic Storage Box)**: Where we keep your files, like your training data and smart brain models.
2.  **RDS (The Mega Notebook)**: A super-secure notebook where we write down every village and every rupee spent. *Note: Locally we use a file called `app.db` (SQLite), but in the sky, we use RDS (PostgreSQL).*
3.  **Bedrock or Gemini (The Super Smart Friend)**: This is the smart AI robot that helps explain things. We can use Amazon Bedrock (Claude) or Google Gemini.
4.  **App Runner (The Engine)**: The powerful engine that runs your Python code so everything works.
5.  **Amplify (The TV Screen)**: This takes your code and turns it into a beautiful website that anyone can see.

---

## 📦 Step 1: Put your Toys in the Magic Box (Amazon S3)

*First, we need to bring your special files up to the sky.*

**a.** Go to the AWS website, search for **S3**, and click the shiny button that says **Create bucket**. (A bucket is just a folder in the sky!)
**b.** Give your bucket a cool, unique name like `samits-resource-optimizer-data`. Don't change any other settings, just click **Create bucket** at the bottom.
**c.** Click on your new bucket name.
**d.** Create two new folders inside it: Name one `data` and the other `models`.
**e.** **Upload time!**
   - Click into the `data` folder, click **Upload**, and drag-and-drop the `training_data.csv` file from your `data/` folder.
   - Go back, click into the `models` folder, click **Upload**, and drag all 6 `.json` files from your `backend/ml/saved_models` folder.
**f.** Write down your bucket's name on a piece of paper. We need it later!

---

## 🗒️ Step 2: Open the Mega Notebook (Amazon RDS)

*Now we need a place to write down all the important numbers.*

**a.** Search for **RDS** in AWS and click **Create database**.
**b.** Choose the **PostgreSQL** engine (it's like a special language for notebooks).
**c.** Make sure you click the **"Free Tier"** button so it doesn't cost you allowance money!
**d.** **Give it a lock**: Type in a username (like `admin`) and a secret password. WRITE THIS PASSWORD DOWN!
**e.** **The Secret Door**: Look for "Public access" and select **Yes**. Look for "VPC Security Group", select **Create new**, and name it `resource-optimizer-db-door`.
**f.** Click **Create database**. It takes a few minutes to build.
**g.** **Fix the Door**: 
   - When it's done building, click its name. Find the "VPC security groups" link and click it.
   - Click **Inbound rules** -> **Edit inbound rules** -> **Add rule**.
   - Choose **PostgreSQL** as the type, and under Source choose **Anywhere-IPv4**.
   - This lets your Sky Engine actually open the notebook!
**h.** Copy the big long link called the **Endpoint** (it looks like `notebook.abc.amazonaws.com`).

---

## 🤖 Step 3: Wake up the Smart Friend (Bedrock or Gemini)

*We want the AI to help us explain the budget decisions.*

### Option A: Amazon Bedrock (Claude)
**a.** Search for **Amazon Bedrock**.
**b.** Scroll down the left menu to the bottom and click **Model access**.
**c.** Click the **Manage model access** button on the top right.
**d.** Find **Anthropic -> Claude 3.5 Sonnet** (or Haiku) and check the box.
**e.** Click **Request model access**.

### Option B: Google Gemini
**a.** Go to [Google AI Studio](https://aistudio.google.com/) and get an **API Key**.
**b.** We will use this in the next step!

---

## ⚙️ Step 4: Start the Engine (AWS App Runner)

*This is where your Python code wakes up and connects to the notebook, the magic box, and the smart robot.*

**a.** Search for **App Runner** and click **Create service**.
**b.** Tell it to look at your **GitHub** account and pick your code repository.
**c.** Tell it how to build the engine:
   - Language: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn backend.api.server:app --host 0.0.0.0 --port 8000`
**d.** **The Secret Handshakes (Environment Variables)**: Add these exactly:
   - `DATABASE_URL`: `postgresql://admin:YOUR_PASSWORD@YOUR_RDS_ENDPOINT/postgres`
   - `S3_BUCKET_NAME`: `[The name of your bucket from Step 1]`
   - `AWS_REGION`: `us-east-1` (or your chosen region)
   - `USE_AWS_BEDROCK`: `true` (if using Option A)
   - `GOOGLE_API_KEY`: `[Your Gemini Key]` (if using Option B)
**e.** **Give the Engine an ID Card**: Under Security, create a new "Instance role" and attach `AmazonS3ReadOnlyAccess` and `AmazonBedrockFullAccess`.
**f.** Click **Deploy**. Copy the big URL it gives you!

---

## 📺 Step 5: Turn on the TV Screen (AWS Amplify)

*Almost done! Let's make the beautiful website.*

**a.** In your code, go to `frontend/src/api.ts`.
**b.** Change `const API_URL = 'http://127.0.0.1:8000';` to the **big URL from Step 4**.
**c.** Push your changes to GitHub.
**d.** Go to AWS and search for **Amplify** -> **Host web app**.
**e.** Connect it to your GitHub and click **Save and Deploy**.

---

## 🎉 YOU DID IT!

AWS will give you a final web link. Click it! 
Your system is now live in the sky. When you click "Run Pipeline", the website talks to the Engine, the Engine asks the AI and reads the Data, and it saves everything in the Mega Notebook! 

---
*Last Updated: 2026-03-08 02:24:51 IST (GMT+5:30)*

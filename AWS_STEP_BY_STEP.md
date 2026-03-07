# 🚀 The Super Simple Guide to Putting Your Game on the Internet

Imagine you built an awesome Lego city in your bedroom. But you want all your friends around the world to play in it! To do that, we have to move your Lego city to a giant, super-fast playground in the sky called **AWS (Amazon Web Services)**.

Here is exactly how we do it, step by step!

---

## 🏗️ The 5 Magic Pieces of the Sky Playground

1.  **S3 (The Magic Storage Box)**: Where we keep your files, like your training data and smart brain models.
2.  **RDS (The Mega Notebook)**: A super-secure notebook where we write down every village and every rupee spent.
3.  **Bedrock (The Super Smart Friend)**: This is "Claude", the super smart AI robot that helps explain things.
4.  **App Runner (The Engine)**: The powerful engine that runs your Python code so everything works.
5.  **Amplify (The TV Screen)**: This takes your code and turns it into a beautiful website that anyone can see.

---

## 📦 Step 1: Put your Toys in the Magic Box (Amazon S3)

*First, we need to bring your special files up to the sky.*

**a.** Go to the AWS website, search for **S3**, and click the shiny button that says **Create bucket**. (A bucket is just a folder in the sky!)
**b.** Give your bucket a cool, unique name like `samits-super-data-bag`. Don't change any other settings, just click **Create bucket** at the bottom.
**c.** Click on your new bucket name.
**d.** Create two new folders inside it: Name one `data` and the other `models`.
**e.** **Upload time!**
   - Click into the `data` folder, click **Upload**, and drag-and-drop the `training_data.csv` file from your computer.
   - Go back, click into the `models` folder, click **Upload**, and drag all 6 `.json` files from your `backend/ml/saved_models` folder.
**f.** Write down your bucket's name on a piece of paper. We need it later!

---

## � Step 2: Open the Mega Notebook (Amazon RDS)

*Now we need a place to write down all the important numbers.*

**a.** Search for **RDS** in AWS and click **Create database**.
**b.** Choose the **PostgreSQL** engine (it's like a special language for notebooks).
**c.** Make sure you click the **"Free Tier"** button so it doesn't cost you allowance money!
**d.** **Give it a lock**: Type in a username (like `admin`) and a secret password. WRITE THIS PASSWORD DOWN!
**e.** **The Secret Door**: Look for "Public access" and select **Yes**. Look for "VPC Security Group", select **Create new**, and name it `my-notebook-door`.
**f.** Click **Create database**. It takes a few minutes to build.
**g.** **Fix the Door**: 
   - When it's done building, click its name. Find the "VPC security groups" link and click it.
   - Click **Inbound rules** -> **Edit inbound rules** -> **Add rule**.
   - Choose **PostgreSQL** as the type, and under Source choose **Anywhere-IPv4**.
   - This lets your Sky Engine actually open the notebook!
**h.** Copy the big long link called the **Endpoint** (it looks like `notebook.abc.amazonaws.com`).

---

## � Step 3: Wake up the Smart Friend (Amazon Bedrock)

*We want to ask the smart robot "Claude" for help.*

**a.** Search for **Amazon Bedrock**.
**b.** Scroll down the left menu to the bottom and click **Model access**.
**c.** Click the **Manage model access** button on the top right.
**d.** Find **Anthropic -> Claude 3.5 Sonnet** and check the box next to it.
**e.** Click **Request model access**. Boom! The robot is awake.

---

## ⚙️ Step 4: Start the Engine (AWS App Runner)

*This is where your Python code wakes up and connects to the notebook, the magic box, and the smart robot.*

**a.** Search for **App Runner** and click **Create service**.
**b.** Tell it to look at your **GitHub** account and pick your code repository.
**c.** Tell it how to build the engine:
   - Language: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn backend.api.server:app --host 0.0.0.0 --port 8000`
**d.** **The Secret Handshakes (Environment Variables)**: You have to tell the Engine where everything else is! Click "Add variable" and type these exactly:
   - `DATABASE_URL`: `postgresql://admin:YOUR_PASSWORD@YOUR_NOTEBOOK_LINK_FROM_STEP_2/postgres`
   - `USE_AWS_BEDROCK`: `true`
   - `AWS_REGION`: `us-east-1` (or whatever region you are using)
   - `S3_BUCKET_NAME`: `[The name of your bucket from Step 1]`
**e.** **Give the Engine an ID Card**: Under Security, create a new "Instance role". *Ask an adult (or use the IAM menu later)* to add `AmazonS3ReadOnlyAccess` and `AmazonBedrockFullAccess` to this role so it's allowed to touch your files and talk to Claude.
**f.** Click **Deploy**. In 5 minutes, it gives you a big URL (link). Copy it!

---

## 📺 Step 5: Turn on the TV Screen (AWS Amplify)

*Almost done! Let's make the beautiful website so people can click buttons.*

**a.** Open your code editor on your computer. Go to `frontend/src/api.ts`.
**b.** Find the line that says `const API_URL = 'http://127.0.0.1:8000';`.
**c.** Change `http://127.0.0.1:8000` to the **big URL you copied in Step 4**. Save the file and push it to GitHub. (This tells the TV screen exactly which Engine to talk to!)
**d.** Go to AWS and search for **Amplify** -> **Host web app**.
**e.** Connect it to your GitHub again. 
**f.** Click **Save and Deploy**.

---

## 🎉 YOU DID IT!

AWS will give you a final web link for your Amplify app. Click it! 
You have successfully taken your Lego city from your bedroom and put it in the sky for the whole world to play with! When you click "Run Pipeline", the TV talks to the Engine, the Engine asks the Smart Robot and reads the Magic Box, and it saves the answer in the Mega Notebook! 

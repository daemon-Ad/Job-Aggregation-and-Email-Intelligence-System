# Use an official lightweight Python image
FROM python:3.10-slim

# Set the working directory inside the container
WORKDIR /app

# Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code into the container
# This copies the entire 'telegram' directory into the '/app' directory
COPY ./telegram/ .

# Explicitly copy the telegram session file
COPY ./telegram/session.session .

# The command to run when the container starts
CMD ["python", "main.py"]

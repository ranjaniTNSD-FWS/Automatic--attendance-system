const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const result = document.getElementById("result");

// START CAMERA
async function startCamera() {

    try {

        const stream = await navigator.mediaDevices.getUserMedia({
            video: true
        });

        video.srcObject = stream;

        result.innerHTML = "✅ Camera Started";

    } catch (error) {

        result.innerHTML = "❌ Camera error";
        console.error(error);
    }
}

// STOP CAMERA
function stopCamera() {

    if (video.srcObject) {

        let tracks = video.srcObject.getTracks();

        tracks.forEach(track => track.stop());

        video.srcObject = null;

        result.innerHTML = "Camera stopped";
    }
}

// CAPTURE + SEND TO BACKEND
async function captureFace() {

    if (!video.srcObject) {
        result.innerHTML = "⚠️ Start camera first";
        return;
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const ctx = canvas.getContext("2d");

    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const image = canvas.toDataURL("image/jpeg");

    result.innerHTML = "🔍 Detecting...";

    try {

        const response = await fetch("/api/recognize", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                image: image
            })

        });

        const data = await response.json();

        if (!data.success) {
            result.innerHTML = "❌ Error: " + data.message;
            return;
        }

        if (data.results.length === 0) {
            result.innerHTML = "No face detected";
            return;
        }

        let output = "";

        data.results.forEach(person => {

            if (person.name === "Unknown") {

                output += "<p>❌ Unknown</p>";

            } else {

                if (person.attendance_marked) {

                    output += `<p>✅ ${person.name} - Marked</p>`;

                } else {

                    output += `<p>ℹ️ ${person.name} - Already marked</p>`;
                }
            }

        });

        result.innerHTML = output;

    } catch (error) {

        result.innerHTML = "Server error";
        console.error(error);
    }
}
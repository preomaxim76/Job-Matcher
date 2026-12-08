const isMobileScreen = window.innerWidth <= 1024;
let path = window.location.pathname;

// *Flash closing
function closeMessage(flash)
{
    flash.style.display = 'none';
}

// *Navigation
document.querySelectorAll(".path").forEach(
    element => element.classList.remove("underline_nav_path")
)
if (path.endsWith("/"))
{
    document.querySelector(".home_path").classList.add("underline_nav_path");
}

else if (path.endsWith("/jobs"))
{
    document.querySelector(".jobs_path").classList.add("underline_nav_path");
}

else if (path.endsWith("/saved_jobs"))
{
    document.querySelector(".saved_jobs_path").classList.add("underline_nav_path");
}

else if (path.endsWith("/about"))
{
    document.querySelector(".about_path").classList.add("underline_nav_path");
}

// *Job search radio 
function checkRadioLabel(label) 
{
    document.querySelectorAll(".radio_label").forEach(
        element => element.classList.remove("radio_label_checked")
    );
    label.classList.add("radio_label_checked");
}


// *AI robot 

// Open chat
async function aiRobotClicked()
{
    if (document.querySelector(".ai_chat").classList.contains("hidden")) 
    {
        document.querySelector(".ai_chat").classList.remove("hidden");
        document.querySelector(".chat_input_field").focus();

        const data = {
            requestedCategory: "firstMessage",
        }

        try
        {
            const response = await fetch("/js/ai_chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(data)
            });

            const responseData = await response.json();
            const newParagraph = document.createElement("p");
            newParagraph.textContent = responseData["message"];
            newParagraph.classList.add("inchat_ai_message")
            document.getElementById("ai_chat_window").appendChild(newParagraph);
        }
        catch (error) 
        {
            console.log("Error with communication between Flask and JavaScript.")
        }
    }
}

// Close chat
async function closeAiChat()
{
    // Delete messages in ai window
    document.querySelector("#ai_chat_window").replaceChildren();
    document.querySelector(".chat_input_field").value = '';
    
    // Delete ai chat history
    try 
    {
        const response = await fetch("/delete_ai_history", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            }
        });

    }
    catch (error)
    {
        console.log("Error with communication between Flask and JavaScript.")
    }

    // Hide ai chat
    document.querySelector(".ai_chat").classList.add("hidden");

}

// If user presses enter while having an ai chat open
if (path.endsWith("/") || path.endsWith("/jobs") || path.endsWith("/saved") || path.endsWith("/about"))
{
    document.querySelector(".chat_input_field").addEventListener("keydown", (event) => {
    if (event.key === "Enter")
    {
        event.preventDefault();
        if (document.querySelector(".chat_input_field").value != "")
        {
            sentMessage();
        }

    }
    });
}

let aiResponded = true;

// Sent message
async function sentMessage()
{
    const chat_field = document.querySelector(".chat_input_field");
    
    const user_message = chat_field.value;
    if (user_message != "" && aiResponded == true)
    {
        aiResponded = false;
        chat_field.value = "";

        const user_message_p = document.createElement("p");
        user_message_p.textContent = user_message;
        user_message_p.classList.add("inchat_user_message");
        document.getElementById("ai_chat_window").appendChild(user_message_p);

        const data = {
            requestedCategory: "reply", 
            message: user_message
        };

        try 
        {
            const response = await fetch("/js/ai_chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(data)
            })

            const responseData = await response.json();
            
            // Adding response to the chat window
            const newParagraph = document.createElement("p");
            newParagraph.textContent = responseData;
            newParagraph.classList.add("inchat_ai_message");
            document.getElementById("ai_chat_window").appendChild(newParagraph);

            aiResponded = true;
        }
        catch (error)
        {
            console.log("Error with communication between Flask and JavaScript.")
        }
    }
    
}

// *Settings
function logOut()
{
    document.querySelector(".logging_out_message").classList.remove("hidden")
}

function closeLogOutWindow()
{
    document.querySelector(".logging_out_message").classList.add("hidden");
}

function addPhoto() 
{
    console.log("Pressed")
}

if (path.endsWith("/settings"))
{
    let avatarName = document.querySelector(".avatar_photo_name");
    const avatarNameLength = avatarName.textContent.trim().length;
    if (avatarNameLength > 13)
    {
        avatarName.textContent = avatarName.textContent.slice(0, 10) + "... . " + avatarName.textContent.slice(-3);
    }
    console.log(avatarNameLength)
}

// *Find Jobs Island

// Add interactive search for location
if (path.endsWith("/") || path.endsWith("/jobs"))
{
    const searchInput = document.getElementById("location_input");
    const listItems = document.querySelectorAll(".location_suggestion");

    searchInput.addEventListener("focus", function() {
        document.querySelector(".location_suggestions").classList.remove("hidden");
    });

    listItems.forEach(item => {
        item.addEventListener("mousedown", function() {
            searchInput.value = item.textContent;
        });
    });

    searchInput.addEventListener("blur", function() {
        document.querySelector(".location_suggestions").classList.add("hidden");
    });

    searchInput.addEventListener("input", function () {
        const input = this.value.toLowerCase();

        listItems.forEach(item => {
            const text = item.textContent.toLowerCase();
            console.log(text)
            if (text.includes(input))
            {
                item.style.display = "";
            }
            else
            {
                item.style.display = "none";
            }
        })
    });

}

// *Find jobs
async function saveUnsave(element)
{   
    let payload;
    let elementSrc;
    
    if (element.src.endsWith("saved.png"))
    {
        elementSrc = "/static/images/save.png"; // Change icon to usual 
        payload = { title: 'unsave', body: element.getAttribute("name") };
    }   
    else
    {
        elementSrc = "/static/images/saved.png"; // Changed icon to save
        payload = { title: 'save', body: element.getAttribute("name") };
    }

    console.log(payload);
    

    try {
        const response = await fetch("/js/save_unsave_jobs", {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload)
        });

        if (!response.ok)
        {
            throw new Error(`HTTP error. Status: ${response.status}`);
        }

        if (response[0] == "Error")
        {
            throw new Error("Error: #TODO: Add description.");
        }
    } 
    catch (error)
    {
        console.error("Error:", error)
    }

    element.src = elementSrc;
}
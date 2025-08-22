import React, { useState, useEffect } from "react";
import axios from "axios";

export default function App() {
  const [workspaces, setWorkspaces] = useState([]);
  const [selectedWorkspace, setSelectedWorkspace] = useState("");
  const [file, setFile] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [chatQuery, setChatQuery] = useState("");
  const [chatAnswer, setChatAnswer] = useState("");

  useEffect(() => {
    axios.get("http://localhost:8000/workspaces/").then((res) => {
      setWorkspaces(res.data.workspaces);
      setSelectedWorkspace(res.data.workspaces[0]);
    });
  }, []);

  const uploadFile = async () => {
    if (!file || !selectedWorkspace) return alert("Select workspace and file");

    const formData = new FormData();
    formData.append("workspace", selectedWorkspace);
    formData.append("file", file);

    const res = await axios.post("http://localhost:8000/upload/", formData);
    alert("Uploaded: " + res.data.filename);
    loadDocuments();
  };

  const loadDocuments = async () => {
    if (!selectedWorkspace) return;
    const res = await axios.get(`http://localhost:8000/documents/${selectedWorkspace}`);
    setDocuments(res.data.documents);
  };

  const askChat = async () => {
    if (!chatQuery) return;
    const res = await axios.post("http://localhost:8000/chat/", {
      workspace: selectedWorkspace,
      query: chatQuery,
    });
    setChatAnswer(res.data.answer);
  };

  useEffect(() => {
    loadDocuments();
  }, [selectedWorkspace]);

  return (
    <div style={{ padding: 20 }}>
      <h1>AI Doc Assistant</h1>

      <label>Workspace:</label>
      <select
        value={selectedWorkspace}
        onChange={(e) => setSelectedWorkspace(e.target.value)}
      >
        {workspaces.map((ws) => (
          <option key={ws} value={ws}>
            {ws}
          </option>
        ))}
      </select>

      <br />
      <br />

      <input type="file" onChange={(e) => setFile(e.target.files[0])} />
      <button onClick={uploadFile}>Upload Document</button>

      <h2>Documents</h2>
      <ul>
        {documents.map((doc) => (
          <li key={doc.path}>
            {doc.path.split("/").pop()} - Dates detected: {doc.dates.join(", ")}
          </li>
        ))}
      </ul>

      <h2>Ask your assistant</h2>
      <input
        type="text"
        value={chatQuery}
        onChange={(e) => setChatQuery(e.target.value)}
        placeholder="When is my student ID expiring?"
      />
      <button onClick={askChat}>Ask</button>

      <p><b>Answer:</b> {chatAnswer}</p>
    </div>
  );
}

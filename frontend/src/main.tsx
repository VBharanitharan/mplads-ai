import React from "react"; import ReactDOM from "react-dom/client"; import { BrowserRouter } from "react-router-dom"; import App from "./App";
import "@fontsource-variable/source-serif-4"; import "@fontsource-variable/public-sans"; import "@fontsource/ibm-plex-mono/400.css"; import "@fontsource/ibm-plex-mono/500.css";
import "./index.css";
document.documentElement.style.fontSize = (localStorage.getItem("fs") ?? "18") + "px";
ReactDOM.createRoot(document.getElementById("root")!).render(<React.StrictMode><BrowserRouter><App /></BrowserRouter></React.StrictMode>);

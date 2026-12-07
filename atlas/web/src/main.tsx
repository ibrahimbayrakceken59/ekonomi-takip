import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./stil.css";
import "@fontsource-variable/inter/index.css";
import "@fontsource/jetbrains-mono/400.css";
import "./tasarim.css";
createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);

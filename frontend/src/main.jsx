import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import "@fontsource-variable/bricolage-grotesque";
import "@fontsource/atkinson-hyperlegible";
import "@fontsource/atkinson-hyperlegible/700.css";
import "@fontsource/noto-nastaliq-urdu";
import App from "./App";
import { SettingsProvider } from "./context/SettingsContext";
import MotionProvider from "./components/ui/MotionProvider";
import { AnnouncementProvider } from "./context/AnnouncementContext";
import { DocumentProvider } from "./context/DocumentContext";
import { BusyProvider } from "./context/BusyContext";
import "./styles/tokens.css";
import "./styles/base.css";
import "./styles/components.css";
import "./styles/pages.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <SettingsProvider>
        <MotionProvider>
          <AnnouncementProvider>
            <BusyProvider>
              <DocumentProvider>
                <App />
              </DocumentProvider>
            </BusyProvider>
          </AnnouncementProvider>
        </MotionProvider>
      </SettingsProvider>
    </BrowserRouter>
  </React.StrictMode>,
);


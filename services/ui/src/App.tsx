import { useState } from "react";
import { CheckIdea } from "./CheckIdea";
import { Discover } from "./Discover";
import { History } from "./History";
import { ProfileForm } from "./ProfileForm";
import { SignIn } from "./SignIn";

const TABS = ["Check an idea", "Find ideas", "Profile", "History"] as const;

export function App() {
  const [tab, setTab] = useState<(typeof TABS)[number]>(TABS[0]);
  // kept for this browser tab only; the API ends it after a few hours
  const [token, setToken] = useState(() => sessionStorage.getItem("token") ?? "");
  const [notice, setNotice] = useState("");

  function keep(value: string, message = "") {
    if (value) sessionStorage.setItem("token", value);
    else sessionStorage.removeItem("token");
    setToken(value);
    setNotice(message);
  }

  const signedOut = () => keep("", "Your sign-in ended. Sign in again.");

  return (
    <main>
      <nav aria-label="Pages">
        {TABS.map((name) => (
          <button type="button" key={name} aria-current={tab === name ? "page" : undefined} onClick={() => setTab(name)}>
            {name}
          </button>
        ))}
        {token && (
          <button type="button" onClick={() => keep("")}>
            Sign out
          </button>
        )}
      </nav>
      {!token && <SignIn notice={notice} onToken={keep} />}
      {/* both stay mounted behind the other pages so their runs go on being watched */}
      {token && (
        <div hidden={tab !== TABS[0]}>
          <CheckIdea token={token} onSignedOut={signedOut} />
        </div>
      )}
      {token && (
        <div hidden={tab !== TABS[1]}>
          <Discover token={token} onSignedOut={signedOut} />
        </div>
      )}
      {tab === "Profile" && token && <ProfileForm token={token} onSignedOut={signedOut} />}
      {tab === "History" && token && <History token={token} onSignedOut={signedOut} />}
    </main>
  );
}

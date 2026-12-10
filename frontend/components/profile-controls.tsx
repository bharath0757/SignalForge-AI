"use client";
import { Button } from "@/components/ui/button";
import type { Profile, Research } from "@/lib/contracts";

type ProfileControlsProps = {
  data: Research | null;
  profile: Profile;
  symbol: string;
  busy: boolean;
  setProfile: (profile: Profile) => void;
  setSymbol: (symbol: string) => void;
  onApply: () => void;
};

export function ProfileControls({
  data,
  profile,
  symbol,
  busy,
  setProfile,
  setSymbol,
  onApply,
}: ProfileControlsProps) {
  return (
    <form
      className="profile-bar"
      onSubmit={(e) => {
        e.preventDefault();
        onApply();
      }}
    >
      <div>
        <label htmlFor="company">Company</label>
        <select
          id="company"
          name="company"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
        >
          {data ? (
            data.companies.map((c) => (
              <option value={c.symbol} key={c.symbol}>
                {c.symbol} · {c.sector}
              </option>
            ))
          ) : (
            <option value="DEMO01">DEMO01</option>
          )}
        </select>
      </div>
      <div>
        <label htmlFor="risk">Risk comfort</label>
        <select
          id="risk"
          name="risk"
          value={profile.risk}
          onChange={(e) =>
            setProfile({
              ...profile,
              risk: e.target.value as Profile["risk"],
            })
          }
        >
          <option value="conservative">Conservative</option>
          <option value="balanced">Balanced</option>
          <option value="aggressive">Aggressive</option>
        </select>
      </div>
      <div>
        <label htmlFor="horizon">Horizon</label>
        <select
          id="horizon"
          name="horizon"
          value={profile.horizon_months}
          onChange={(e) =>
            setProfile({
              ...profile,
              horizon_months: Number(e.target.value),
            })
          }
        >
          <option value={3}>3 months</option>
          <option value={12}>12 months</option>
          <option value={36}>3 years</option>
        </select>
      </div>
      <div>
        <label htmlFor="experience">Experience</label>
        <select
          id="experience"
          name="experience"
          value={profile.experience}
          onChange={(e) =>
            setProfile({
              ...profile,
              experience: e.target.value as Profile["experience"],
            })
          }
        >
          <option value="beginner">First-time investor</option>
          <option value="experienced">Experienced</option>
        </select>
      </div>
      <div>
        <label htmlFor="language">Explanation</label>
        <select
          id="language"
          name="language"
          value={profile.language}
          onChange={(e) =>
            setProfile({
              ...profile,
              language: e.target.value as Profile["language"],
            })
          }
        >
          <option value="en">English</option>
          <option value="hi">हिन्दी</option>
          <option value="te">తెలుగు</option>
        </select>
      </div>
      <Button type="submit" variant="outline" disabled={busy || !data}>
        Apply context
      </Button>
    </form>
  );
}

import { useQuery } from "@tanstack/react-query";

interface CoachingProfile {
  archetype: string;
  strengths: string[];
  weaknesses: string[];
  recommended_focus: string;
  last_updated_at: string | null;
}

export default function CoachingHub() {
  const { data: profile, isLoading, error } = useQuery<CoachingProfile>({
    queryKey: ["coachingProfile"],
    queryFn: async () => {
      const token = localStorage.getItem("token");
      const res = await fetch(`${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/v1/coaching/profile`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!res.ok) throw new Error("Failed to fetch coaching profile");
      return res.json();
    }
  });

  if (isLoading) return <div className="text-white text-center mt-20">Loading AI Insights...</div>;
  if (error) return <div className="text-red-500 text-center mt-20">Error loading coaching profile.</div>;
  if (!profile) return null;

  return (
    <div className="max-w-4xl mx-auto mt-12 p-6">
      <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-emerald-400 mb-8">
        AI Coaching Hub
      </h1>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Archetype Card */}
        <div className="bg-white/5 border border-white/10 rounded-2xl p-6 shadow-xl backdrop-blur-sm hover:border-white/20 transition-all">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-2">Player Archetype</h2>
          <div className="text-3xl font-bold text-white mb-2">{profile.archetype}</div>
          <p className="text-sm text-gray-400">
            Based on your recent games, our AI has classified your playstyle.
          </p>
        </div>

        {/* Recommended Focus */}
        <div className="bg-gradient-to-br from-emerald-900/40 to-emerald-800/20 border border-emerald-500/30 rounded-2xl p-6 shadow-xl">
          <h2 className="text-sm font-semibold text-emerald-400 uppercase tracking-wider mb-2">Recommended Focus</h2>
          <p className="text-lg text-emerald-100 font-medium">
            {profile.recommended_focus}
          </p>
        </div>

        {/* Strengths */}
        <div className="bg-white/5 border border-white/10 rounded-2xl p-6 shadow-xl">
          <h2 className="text-sm font-semibold text-blue-400 uppercase tracking-wider mb-4 flex items-center gap-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
            Key Strengths
          </h2>
          {profile.strengths.length > 0 ? (
            <ul className="space-y-3">
              {profile.strengths.map((s, i) => (
                <li key={i} className="flex items-center gap-3 text-gray-200">
                  <div className="w-2 h-2 rounded-full bg-blue-500"></div>
                  {s}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500 italic">Play more games to reveal strengths.</p>
          )}
        </div>

        {/* Weaknesses */}
        <div className="bg-white/5 border border-white/10 rounded-2xl p-6 shadow-xl">
          <h2 className="text-sm font-semibold text-red-400 uppercase tracking-wider mb-4 flex items-center gap-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>
            Areas for Improvement
          </h2>
          {profile.weaknesses.length > 0 ? (
            <ul className="space-y-3">
              {profile.weaknesses.map((w, i) => (
                <li key={i} className="flex items-center gap-3 text-gray-200">
                  <div className="w-2 h-2 rounded-full bg-red-500"></div>
                  {w}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500 italic">Play more games to identify weaknesses.</p>
          )}
        </div>
      </div>
    </div>
  );
}

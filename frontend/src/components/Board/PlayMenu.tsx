interface Props {
  onPlayHuman: () => void;
  onPlayBot: () => void;
}

export default function PlayMenu({ onPlayHuman, onPlayBot }: Props) {
  return (
    <div className="bg-panel rounded-xl p-8 border border-gray-800 text-center max-w-md mx-auto">
      <h2 className="text-2xl font-bold text-accent mb-6">Play Chess</h2>
      <div className="space-y-4">
        <button
          onClick={onPlayHuman}
          className="w-full py-4 bg-accent text-white rounded-lg font-bold text-lg hover:bg-accent/90 transition shadow-lg flex items-center justify-center gap-3"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" /></svg>
          Play vs Human
        </button>
        <button
          onClick={onPlayBot}
          className="w-full py-4 bg-gray-700 text-white rounded-lg font-bold text-lg hover:bg-gray-600 transition shadow-lg flex items-center justify-center gap-3"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>
          Play vs Bot
        </button>
      </div>
    </div>
  );
}

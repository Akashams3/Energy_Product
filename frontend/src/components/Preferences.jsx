import { useState } from 'react';
import { motion } from 'framer-motion';
import { IndianRupee, Settings2, Cpu, CloudSun, Sun, Snowflake, CloudRain, Leaf, Save, CheckCircle2 } from 'lucide-react';
import clsx from 'clsx';

const API_BASE = 'http://localhost:8000/api';

const SEASONS = [
  { id: 'summer', label: 'SUMMER', icon: Sun, emoji: '☀️', color: 'yellow-400', solar: '100%', desc: 'Peak solar output' },
  { id: 'winter', label: 'WINTER', icon: Snowflake, emoji: '❄️', color: 'blue-400', solar: '60%', desc: 'Reduced sunlight' },
  { id: 'monsoon', label: 'MONSOON', icon: CloudRain, emoji: '🌧️', color: 'cyan-400', solar: '40%', desc: 'Heavy cloud cover' },
  { id: 'autumn', label: 'AUTUMN', icon: Leaf, emoji: '🍂', color: 'orange-400', solar: '75%', desc: 'Moderate conditions' },
];

const EXAMPLE_PREFERENCES = [
  "I stay in the hall during morning and evening. I use AC in bedroom at night.",
  "Working from home in study room 9 AM to 6 PM. Run washing machine on weekends morning.",
  "Kids are in their room after school 3 PM onwards. Kitchen is busy morning 7-9 AM and evening 6-8 PM.",
  "I prefer minimal AC usage. Use fans mostly. Turn off all lights by 11 PM.",
];

export default function Preferences({
  season, setSeason,
  prefText, setPrefText,
  budget, setBudget,
  mode, setMode,
  energySources,
  onSaved,
}) {
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    try {
      const res = await fetch(`${API_BASE}/preferences`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          monthly_budget: budget,
          cost_per_unit: 7.5,
          preferences_text: prefText,
          mode,
          season,
          energy_sources: energySources,
        }),
      });
      if (res.ok) {
        setSaved(true);
        if (onSaved) onSaved();
        setTimeout(() => setSaved(false), 3000);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setSaving(false);
    }
  };

  const modeConfig = {
    savings: { color: 'text-blue-400 border-blue-400/30 bg-blue-400/10', label: '💰 Max Savings' },
    balanced: { color: 'text-neon border-neon/30 bg-neon/10', label: '⚖️ Balanced' },
    comfort: { color: 'text-orange-400 border-orange-400/30 bg-orange-400/10', label: '😌 Max Comfort' },
  };

  return (
    <div className="space-y-6">
      {/* ── TITLE ──────────────────────────────────────── */}
      <div>
        <h2 className="font-syne font-bold text-2xl text-white flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-neon/10 border border-neon/30 flex items-center justify-center">
            <CloudSun className="w-4 h-4 text-neon" />
          </div>
          SEASON & PREFERENCES
        </h2>
        <p className="text-sm text-textMuted font-outfit mt-2 ml-11">
          Tell us about the weather and your daily habits. The AI uses this to create your perfect schedule.
        </p>
      </div>

      {/* ── SEASON PICKER ──────────────────────────────── */}
      <div className="glass-card p-6">
        <h3 className="font-syne font-bold text-sm uppercase text-white/60 mb-4 tracking-wider">
          Current Weather Season
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3" id="season-picker">
          {SEASONS.map((s, i) => (
            <motion.button
              key={s.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              onClick={() => setSeason(s.id)}
              className={clsx('season-card', season === s.id ? 'selected' : 'unselected')}
              id={`season-${s.id}`}
            >
              <div className="text-3xl mb-2">{s.emoji}</div>
              <div className="font-syne font-bold text-sm text-white">{s.label}</div>
              <div className="text-[10px] font-mono text-textMuted mt-1">{s.desc}</div>
              {energySources?.solar_enabled && (
                <div className={clsx(
                  'text-[10px] font-mono mt-2 px-2 py-0.5 rounded-full inline-block',
                  season === s.id ? 'bg-neon/10 text-neon' : 'bg-white/5 text-white/30'
                )}>
                  ☀ Solar: {s.solar}
                </div>
              )}
            </motion.button>
          ))}
        </div>
      </div>

      {/* ── BUDGET & MODE ──────────────────────────────── */}
      <div className="glass-card p-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          {/* Budget */}
          <div>
            <label className="text-xs font-mono text-textMuted uppercase mb-2 block tracking-wider">
              <IndianRupee className="w-3 h-3 inline mr-1" />
              Monthly Budget (₹)
            </label>
            <div className="relative">
              <IndianRupee className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
              <input
                type="number"
                value={budget}
                onChange={(e) => setBudget(Number(e.target.value))}
                className="w-full bg-black/40 border border-white/10 rounded-xl py-3 pl-10 pr-4 text-white focus:border-neon focus:ring-1 focus:ring-neon font-mono text-lg"
                id="input-budget"
              />
            </div>
            <div className="text-xs font-mono text-textMuted mt-2">
              ≈ {budget > 0 ? (budget / 7.5).toFixed(0) : 0} kWh at ₹7.5/unit
            </div>
          </div>

          {/* Mode */}
          <div>
            <label className="text-xs font-mono text-textMuted uppercase mb-2 block tracking-wider">
              <Settings2 className="w-3 h-3 inline mr-1" />
              Operation Mode
            </label>
            <div className="flex gap-2">
              {Object.entries(modeConfig).map(([m, cfg]) => (
                <button
                  key={m}
                  onClick={() => setMode(m)}
                  className={clsx(
                    'flex-1 py-2.5 rounded-xl font-syne text-xs transition-all border',
                    mode === m ? cfg.color : 'text-white/40 border-white/5 hover:border-white/20 bg-transparent'
                  )}
                  id={`mode-${m}`}
                >
                  {cfg.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* ── PREFERENCE TEXT ─────────────────────────────── */}
      <div className="glass-card p-6">
        <label className="block">
          <div className="flex items-center gap-2 mb-3">
            <Cpu className="w-4 h-4 text-neon" />
            <span className="text-xs font-mono text-textMuted uppercase tracking-wider">
              Your Daily Routine & Preferences
            </span>
          </div>
          <textarea
            value={prefText}
            onChange={(e) => setPrefText(e.target.value)}
            placeholder="Describe your daily routine and preferences..."
            className="w-full min-h-[140px] bg-black/40 border border-white/10 rounded-xl p-4 text-white placeholder:text-white/20 focus:border-neon focus:ring-1 focus:ring-neon font-outfit text-sm resize-none leading-relaxed"
            id="input-preferences"
          />
        </label>
        
        {/* Example prompts */}
        <div className="mt-4">
          <p className="text-[10px] font-mono text-white/30 mb-2 uppercase tracking-wider">Example prompts (click to use):</p>
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_PREFERENCES.map((ex, i) => (
              <button
                key={i}
                onClick={() => setPrefText(ex)}
                className="text-xs font-outfit text-white/40 bg-white/5 hover:bg-white/10 px-3 py-1.5 rounded-lg transition-colors text-left leading-snug"
              >
                "{ex.substring(0, 60)}..."
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* ── SAVE BUTTON ────────────────────────────────── */}
      <div className="flex justify-end">
        <button
          onClick={handleSave}
          disabled={saving}
          className="btn-primary flex items-center gap-2"
          id="btn-save-preferences"
        >
          {saved ? (
            <>
              <CheckCircle2 className="w-5 h-5" />
              SAVED!
            </>
          ) : saving ? (
            'SAVING...'
          ) : (
            <>
              <Save className="w-5 h-5" />
              SAVE PREFERENCES
            </>
          )}
        </button>
      </div>
    </div>
  );
}

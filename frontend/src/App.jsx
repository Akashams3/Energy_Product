import { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Package, Sun, CloudSun, Sparkles, ChevronRight, ChevronLeft, Check, LayoutDashboard } from 'lucide-react';
import Header from './components/Header';
import AddAppliance from './components/AddAppliance';
import EnergySource from './components/EnergySource';
import Preferences from './components/Preferences';
import Schedule from './components/Schedule';
import Dashboard from './components/Dashboard';

const STEPS = [
  { id: 0, label: 'APPLIANCES', icon: Package, desc: 'Add your devices' },
  { id: 1, label: 'ENERGY', icon: Sun, desc: 'Configure sources' },
  { id: 2, label: 'PREFERENCES', icon: CloudSun, desc: 'Season & habits' },
  { id: 3, label: 'SCHEDULE', icon: Sparkles, desc: 'AI output' },
  { id: 4, label: 'DASHBOARD', icon: LayoutDashboard, desc: 'Charts & stats' },
];

function App() {
  const [currentStep, setCurrentStep] = useState(0);
  const [appliancesSaved, setAppliancesSaved] = useState(false);
  const [energySources, setEnergySources] = useState({
    solar_enabled: false,
    solar_capacity_kw: 3,
    eb_enabled: true,
    battery_enabled: false,
    battery_capacity_kwh: 5,
    power_cut: false,
  });
  const [season, setSeason] = useState('summer');
  const [prefText, setPrefText] = useState('');
  const [budget, setBudget] = useState(2000);
  const [mode, setMode] = useState('balanced');
  const [prefsSaved, setPrefsSaved] = useState(false);
  const [scheduleData, setScheduleData] = useState(null);
  const [theme, setTheme] = useState('dark');
  const toggleTheme = useCallback(() => setTheme(t => t === 'dark' ? 'light' : 'dark'), []);

  const next = useCallback(() => setCurrentStep((s) => Math.min(s + 1, 4)), []);
  const prev = useCallback(() => setCurrentStep((s) => Math.max(s - 1, 0)), []);

  const slideVariants = {
    enter: (dir) => ({ x: dir > 0 ? 300 : -300, opacity: 0 }),
    center: { x: 0, opacity: 1 },
    exit: (dir) => ({ x: dir < 0 ? 300 : -300, opacity: 0 }),
  };

  return (
    <div className={`min-h-screen text-textMain selection:bg-neon selection:text-black pb-20 ${theme === 'light' ? 'light' : ''}`}>
      <Header theme={theme} toggleTheme={toggleTheme} />
      
      <main className="max-w-5xl mx-auto px-6 pt-8">
        {/* ── STEPPER ──────────────────────────────────── */}
        <div className="flex items-center mb-10 px-4" id="stepper-nav">
          {STEPS.map((step, i) => (
            <div key={step.id} className="flex items-center flex-1 last:flex-none">
              <button
                onClick={() => setCurrentStep(i)}
                className="flex flex-col items-center gap-1.5 group"
                id={`step-${i}`}
              >
                <div
                  className={`stepper-dot ${
                    i === currentStep ? 'active' : i < currentStep ? 'completed' : 'upcoming'
                  }`}
                >
                  {i < currentStep ? (
                    <Check className="w-5 h-5" />
                  ) : (
                    <step.icon className="w-5 h-5" />
                  )}
                </div>
                <span
                  className={`text-[10px] font-syne font-bold tracking-wider hidden sm:block ${
                    i === currentStep ? 'text-neon' : i < currentStep ? 'text-neon/60' : 'text-white/30'
                  }`}
                >
                  {step.label}
                </span>
              </button>
              {i < STEPS.length - 1 && (
                <div className={`stepper-line ${i < currentStep ? 'active' : 'upcoming'}`} />
              )}
            </div>
          ))}
        </div>

        {/* ── STEP CONTENT ─────────────────────────────── */}
        <AnimatePresence mode="wait" custom={1}>
          <motion.div
            key={currentStep}
            custom={1}
            variants={slideVariants}
            initial="enter"
            animate="center"
            exit="exit"
            transition={{ type: 'spring', stiffness: 300, damping: 30 }}
          >
            {currentStep === 0 && (
              <AddAppliance 
                onSaved={() => setAppliancesSaved(true)} 
              />
            )}
            {currentStep === 1 && (
              <EnergySource
                energySources={energySources}
                setEnergySources={setEnergySources}
              />
            )}
            {currentStep === 2 && (
              <Preferences
                season={season}
                setSeason={setSeason}
                prefText={prefText}
                setPrefText={setPrefText}
                budget={budget}
                setBudget={setBudget}
                mode={mode}
                setMode={setMode}
                energySources={energySources}
                onSaved={() => setPrefsSaved(true)}
              />
            )}
            {currentStep === 3 && (
              <Schedule
                energySources={energySources}
                season={season}
                mode={mode}
                budget={budget}
                prefText={prefText}
                onScheduleGenerated={setScheduleData}
              />
            )}
            {currentStep === 4 && (
              <Dashboard scheduleData={scheduleData} />
            )}
          </motion.div>
        </AnimatePresence>

        {/* ── NAVIGATION BUTTONS ───────────────────────── */}
        <div className="flex justify-between mt-8 px-2">
          <button
            onClick={prev}
            disabled={currentStep === 0}
            className="btn-secondary flex items-center gap-2 disabled:opacity-20 disabled:cursor-not-allowed"
            id="btn-prev"
          >
            <ChevronLeft className="w-4 h-4" />
            BACK
          </button>

          {currentStep < 4 ? (
            <button
              onClick={next}
              className="btn-primary flex items-center gap-2"
              id="btn-next"
            >
              NEXT
              <ChevronRight className="w-4 h-4" />
            </button>
          ) : (
            <div />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;

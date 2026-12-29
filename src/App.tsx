import { useEffect, useMemo, useState } from 'react';
import {
  ArrowDownRight,
  ArrowRight,
  Award,
  BookOpen,
  Check,
  ChevronDown,
  CircleHelp,
  Compass,
  Download,
  FileSpreadsheet,
  GraduationCap,
  MapPin,
  Menu,
  Phone,
  Search,
  Sparkles,
  Target,
  X,
} from 'lucide-react';

type UndergraduateStream = 'Engineering' | 'Medical' | 'Commerce' | 'Arts';
type PostgraduateStream = 'Postgraduate' | 'Postgraduate Engineering' | 'Postgraduate Medical' | 'Postgraduate Arts';
type Stream = UndergraduateStream | PostgraduateStream;
type AdmissionLevel = 'Undergraduate' | 'Postgraduate';
type Exam = {
  code: string;
  name: string;
  short_name: string;
  stream: Stream;
  max_score: number | null;
  supports_rank: boolean;
  supports_percentile: boolean;
  supports_score: boolean;
  description: string;
};
type Meta = {
  exams: Exam[];
  states: string[];
  categories: string[];
};
type Prediction = {
  session_id: string;
  total_results: number;
  ai_guidance_summary: string[];
  results: {
    rank_order: number;
    college_name: string;
    college_short_name: string;
    city: string;
    state: string;
    branch_name: string;
    exam_name: string;
    prediction_tier: string;
    probability_pct: number;
    annual_fee_inr: number;
    median_package_lpa: number | null;
    nirf_rank: number | null;
    student_metric_display: string;
    latest_closing_value: number;
    five_year_avg_closing: number;
    trend_direction: string;
    cutoff_history: { year: number; closing_value: number; round_name: string }[];
  }[];
};

const undergraduateStreams: UndergraduateStream[] = ['Engineering', 'Medical', 'Commerce', 'Arts'];
const postgraduateStreams: { label: string; stream: PostgraduateStream }[] = [
  { label: 'Management', stream: 'Postgraduate' },
  { label: 'Engineering', stream: 'Postgraduate Engineering' },
  { label: 'Medical', stream: 'Postgraduate Medical' },
  { label: 'Arts', stream: 'Postgraduate Arts' },
];
const defaultExamCodes: Record<Stream, string> = {
  Engineering: 'JEE_MAIN',
  Medical: 'NEET_UG',
  Commerce: 'CUET_UG',
  Arts: 'CUET_UG_ARTS',
  Postgraduate: 'CAT',
  'Postgraduate Engineering': 'GATE_PG',
  'Postgraduate Medical': 'NEET_PG',
  'Postgraduate Arts': 'CUET_PG_ARTS',
};
const defaultMetrics: Record<Stream, Metric> = {
  Engineering: 'rank',
  Medical: 'rank',
  Commerce: 'score',
  Arts: 'score',
  Postgraduate: 'percentile',
  'Postgraduate Engineering': 'score',
  'Postgraduate Medical': 'rank',
  'Postgraduate Arts': 'score',
};

const programs = [
  'Engineering', 'Medicine & Dentistry', 'Arts & Humanities', 'Business',
  'MBA & PGDM', 'Nursing & Health', 'Pharmacy', 'Education & More',
];

const collegeRegions = [
  { region: 'National institutes', colleges: 'IITs · NITs · IIITs · GFTIs' },
  { region: 'Delhi', colleges: 'IIT Delhi · DTU · NSUT · IIIT Delhi · JNU' },
  { region: 'Mumbai & Pune', colleges: 'IIT Bombay · VJTI · ICT Mumbai · COEP' },
  { region: 'South India', colleges: 'CEG Anna University · NIT Trichy · CET Trivandrum' },
  { region: 'East India', colleges: 'Jadavpur University · NIT Rourkela · NIT Durgapur' },
  { region: 'North & Central India', colleges: 'HBTU Kanpur · IET Lucknow · IIIT Allahabad · MANIT Bhopal' },
];

const flyerImages = [
  { src: `${import.meta.env.BASE_URL}images/monica-admission-open.jpeg`, alt: 'Monica Education admission-open flyer listing MBA, BBA, B.Tech, diploma, hotel management, BCA, MCA, nursing, pharmacy and education courses.' },
  { src: `${import.meta.env.BASE_URL}images/monica-course-guide.jpeg`, alt: 'Monica Education course guide with admission guidance, scholarships and course categories.' },
  { src: `${import.meta.env.BASE_URL}images/monica-college-options.jpeg`, alt: 'Monica Education college options and admissions flyer with universities across India and abroad.' },
  { src: `${import.meta.env.BASE_URL}images/monica-scholarship.jpeg`, alt: 'Monica Education flyer about placement guidance, scholarship assistance and admissions.' },
];

const metricField = { rank: 'air_rank', percentile: 'percentile', score: 'score' } as const;
type Metric = keyof typeof metricField;

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '') ?? '';
const apiUrl = (path: string) => `${apiBaseUrl}${path}`;

async function readApiResponse<T>(response: Response): Promise<T> {
  let data: unknown;
  try {
    data = await response.json();
  } catch {
    const message = response.ok
      ? 'The service returned an unreadable response. Please try again.'
      : `The predictor service could not complete this request (error ${response.status}). Please try again shortly.`;
    throw new Error(message);
  }

  if (!response.ok) {
    const detail = data && typeof data === 'object' && 'detail' in data ? data.detail : undefined;
    throw new Error(typeof detail === 'string'
      ? detail
      : `The predictor service could not complete this request (error ${response.status}). Please try again shortly.`);
  }

  return data as T;
}

function App() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [apiError, setApiError] = useState('');
  const [loading, setLoading] = useState(false);
  const [admissionLevel, setAdmissionLevel] = useState<AdmissionLevel>('Undergraduate');
  const [stream, setStream] = useState<Stream>('Engineering');
  const [examCode, setExamCode] = useState('JEE_MAIN');
  const [metric, setMetric] = useState<Metric>('rank');
  const [metricValue, setMetricValue] = useState('');
  const [category, setCategory] = useState('General');
  const [gender, setGender] = useState('Female');
  const [state, setState] = useState('Jharkhand');
  const [qualificationPercentage, setQualificationPercentage] = useState('');
  const [institutionType, setInstitutionType] = useState('All');
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [tier, setTier] = useState('All chances');
  const [search, setSearch] = useState('');
  const [visibleCount, setVisibleCount] = useState(8);
  const [enquiryName, setEnquiryName] = useState('');
  const [enquiryPhone, setEnquiryPhone] = useState('');
  const [enquiryEmail, setEnquiryEmail] = useState('');
  const [enquiryMessage, setEnquiryMessage] = useState('');
  const [enquirySending, setEnquirySending] = useState(false);

  useEffect(() => {
    fetch(apiUrl('/api/meta'))
      .then((response) => readApiResponse<Meta>(response))
      .then((data) => {
        setMeta(data);
        if (data.states.includes('Jharkhand')) setState('Jharkhand');
      })
      .catch(() => setApiError('Predictor service is offline. Connect the CollegeCompass API to view live predictions.'));
  }, []);

  const exams = useMemo(() => meta?.exams.filter((exam) => exam.stream === stream) ?? [], [meta, stream]);
  const activeExam = exams.find((exam) => exam.code === examCode);
  const isPostgraduate = admissionLevel === 'Postgraduate';
  const results = useMemo(() => {
    if (!prediction) return [];
    const query = search.trim().toLowerCase();
    return prediction.results.filter((item) => {
      const matchesTier = tier === 'All chances' || item.prediction_tier === tier;
      const matchesSearch = !query || `${item.college_name} ${item.city} ${item.branch_name} ${item.exam_name}`.toLowerCase().includes(query);
      return matchesTier && matchesSearch;
    });
  }, [prediction, search, tier]);

  useEffect(() => setVisibleCount(8), [prediction, search, tier]);

  const selectStream = (next: Stream) => {
    setStream(next);
    const defaultExamCode = defaultExamCodes[next];
    const nextExam = meta?.exams.find((exam) => exam.code === defaultExamCode && exam.stream === next);
    setExamCode(nextExam?.code ?? meta?.exams.find((exam) => exam.stream === next)?.code ?? defaultExamCode);
    setMetric(nextExam?.supports_rank ? 'rank' : nextExam?.supports_percentile ? 'percentile' : nextExam?.supports_score ? 'score' : defaultMetrics[next]);
    setMetricValue('');
    setPrediction(null);
  };

  const selectAdmissionLevel = (next: AdmissionLevel) => {
    setAdmissionLevel(next);
    setQualificationPercentage('');
    selectStream(next === 'Postgraduate' ? 'Postgraduate' : 'Engineering');
  };

  const selectExam = (code: string) => {
    const next = exams.find((exam) => exam.code === code);
    setExamCode(code);
    setMetric(next?.supports_rank ? 'rank' : next?.supports_percentile ? 'percentile' : 'score');
    setMetricValue('');
    setPrediction(null);
  };

  const runPrediction = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setApiError('');
    setLoading(true);
    try {
      const examRecord = { exam_code: examCode, exam_year: 2026, [metricField[metric]]: Number(metricValue) };
      const response = await fetch(apiUrl('/api/predict'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          stream,
          category,
          gender,
          domicile_state: state,
          qualification_percentage: Number(qualificationPercentage),
          exam_records: [examRecord],
          preferences: {
            institution_types: institutionType === 'All' ? ['Government', 'Semi-Government'] : [institutionType],
            institution_categories: [],
            branches: [],
            location_preference: 'All India',
            selected_states: [],
            preferred_college_ids: [],
            show_all_matching: false,
          },
        }),
      });
      const data = await readApiResponse<Prediction>(response);
      setPrediction(data);
      setTier('All chances');
      setSearch('');
      document.getElementById('predictor-results')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (error) {
      setApiError(error instanceof Error ? error.message : 'Unable to reach the college predictor.');
    } finally {
      setLoading(false);
    }
  };

  const submitEnquiry = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!prediction) return;
    setEnquiryMessage('');
    setEnquirySending(true);
    try {
      const response = await fetch(apiUrl('/api/enquiries'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prediction_session_id: prediction.session_id,
          student_name: enquiryName,
          phone: enquiryPhone,
          email: enquiryEmail,
          state,
          stream,
          target_exams: activeExam?.short_name ?? examCode,
          preferred_colleges_note: 'Counselling follow-up requested from the college predictor.',
        }),
      });
      await readApiResponse<unknown>(response);
      setEnquiryMessage('Request received. Our counselling team will be in touch.');
      setEnquiryName('');
      setEnquiryPhone('');
      setEnquiryEmail('');
    } catch (error) {
      setEnquiryMessage(error instanceof Error ? error.message : 'Unable to send your request right now.');
    } finally {
      setEnquirySending(false);
    }
  };

  const metricOptions = [
    { key: 'rank' as const, label: 'All India rank', supported: activeExam?.supports_rank },
    { key: 'percentile' as const, label: 'Percentile', supported: activeExam?.supports_percentile },
    { key: 'score' as const, label: `Score${activeExam?.max_score ? ` / ${activeExam.max_score}` : ''}`, supported: activeExam?.supports_score },
  ].filter((option) => option.supported);

  const jumpToPredictor = () => document.getElementById('predictor')?.scrollIntoView({ behavior: 'smooth' });

  return (
    <>
      <header className="site-header">
        <a className="brand" href="#home" aria-label="Monica Education home">
          <span className="brand-mark"><GraduationCap size={23} strokeWidth={2.2} /></span>
          <span className="brand-name">monica<span>education</span></span>
        </a>
        <button className="menu-toggle" aria-label={menuOpen ? 'Close navigation' : 'Open navigation'} onClick={() => setMenuOpen(!menuOpen)}>
          {menuOpen ? <X size={21} /> : <Menu size={21} />}
        </button>
        <nav className={menuOpen ? 'main-nav is-open' : 'main-nav'} aria-label="Main navigation">
          <a onClick={() => setMenuOpen(false)} href="#programs">Programs</a>
          <a onClick={() => setMenuOpen(false)} href="#colleges">Colleges</a>
          <a onClick={() => setMenuOpen(false)} href="#approach">Our approach</a>
          <a onClick={() => setMenuOpen(false)} href="#contact">Contact</a>
          <button className="nav-cta" onClick={() => { setMenuOpen(false); jumpToPredictor(); }}>Find my college <ArrowRight size={15} /></button>
        </nav>
      </header>

      <main>
        <section className="hero" id="home">
          <div className="hero-orbit orbit-one" aria-hidden="true" />
          <div className="hero-orbit orbit-two" aria-hidden="true" />
          <div className="hero-content">
            <div className="eyebrow eyebrow-light"><span className="eyebrow-dot" /> COLLEGE GUIDANCE, MADE SIMPLE</div>
            <h1>Find the perfect<br /><em>college for you</em></h1>
            <p className="hero-lede">Explore courses and find the college that fits you.</p>
            <div className="hero-actions">
              <button className="button button-coral" onClick={jumpToPredictor}>Find my college <ArrowRight size={17} /></button>
              <a className="hero-phone" href="tel:+917004730285"><span className="phone-icon"><Phone size={15} /></span> Talk to our team</a>
            </div>
            <div className="hero-footnote"><span><Check size={14} /> Free guidance</span><span><Check size={14} /> Clear options</span><span><Check size={14} /> Scholarship support</span></div>
          </div>
          <div className="hero-stamp" aria-label="Serving students from Jamshedpur">
            <span className="stamp-icon"><Compass size={23} /></span>
            <span><strong>Start here.</strong><small>We’ll help you choose.</small></span>
            <ArrowDownRight className="stamp-arrow" size={19} />
          </div>
          <div className="hero-bottomline"><span>YOUR FUTURE. YOUR NEXT STEP.</span><span>JAMSHEDPUR · INDIA</span></div>
        </section>

        <section className="intro-band" aria-label="Our education guidance">
          <div className="intro-tag"><span className="mini-spark"><Sparkles size={15} /></span> Admissions, made clear</div>
          <p>Clear choices. <strong>Confident next steps.</strong></p>
          <a href="#approach" className="text-link">Meet your guide <ArrowRight size={15} /></a>
        </section>

        <section className="programs-section section-pad" id="programs">
          <div className="section-heading">
            <div><div className="eyebrow"><span className="eyebrow-dot" /> EXPLORE YOUR PATH</div><h2>Choose a course.<br /><em>Shape what’s next.</em></h2></div>
            <p>Popular study paths, with personal guidance to find your fit.</p>
          </div>
          <div className="program-grid">
            {programs.map((program, index) => (
              <a
                className={`program-item program-${index + 1}`}
                href={['Engineering', 'Medicine & Dentistry', 'Arts & Humanities', 'Business', 'MBA & PGDM', 'Nursing & Health'].includes(program) ? '#predictor' : '#contact'}
                onClick={['Engineering', 'Medicine & Dentistry', 'Arts & Humanities', 'Business', 'MBA & PGDM', 'Nursing & Health'].includes(program) ? (event) => {
                  event.preventDefault();
                  if (program === 'MBA & PGDM') {
                    selectAdmissionLevel('Postgraduate');
                  } else if (program === 'Arts & Humanities' || program === 'Engineering' || program === 'Medicine & Dentistry' || program === 'Nursing & Health') {
                    selectAdmissionLevel('Undergraduate');
                    selectStream(program === 'Arts & Humanities' ? 'Arts' : program === 'Medicine & Dentistry' || program === 'Nursing & Health' ? 'Medical' : 'Engineering');
                  } else {
                    selectAdmissionLevel('Undergraduate');
                    selectStream('Commerce');
                  }
                  jumpToPredictor();
                } : undefined}
                key={program}
              >
                <span className="program-number">0{index + 1}</span><span className="program-label">{program}</span><ArrowRight size={16} className="program-arrow" />
              </a>
            ))}
          </div>
          <div className="program-note"><BookOpen size={16} /> Need a different course? Our team can help.</div>
        </section>

        <section className="predictor-section" id="predictor">
          <div className="predictor-shell">
            <div className="predictor-intro">
              <div className="predictor-heading">
                <div className="eyebrow eyebrow-light"><span className="eyebrow-dot" /> FREE COLLEGE PREDICTOR</div>
                <h2>Turn your score into<br /><em>your next best move.</em></h2>
                <p>Find government and GFTI matches for your exam score.</p>
              </div>
              <div className="predictor-steps" aria-label="How the predictor works">
                <div><span>01</span><p><strong>Choose a course</strong><small>Pick your level and exam</small></p></div>
                <div><span>02</span><p><strong>Enter your score</strong><small>Rank, percentile or marks</small></p></div>
                <div><span>03</span><p><strong>Compare colleges</strong><small>See chances and cutoffs</small></p></div>
              </div>
            </div>
            <div className="predictor-workspace">
            <form className="predictor-form" onSubmit={runPrediction}>
              <div className="form-title-row"><div><span className="form-kicker">START WITH YOUR EXAM</span><h3>Your details. Your matches.</h3></div><span className="form-time"><Sparkles size={14} /> 2 min</span></div>
              <div className="form-field">
                <label>College prediction level</label>
                <div className="stream-options admission-level-options">
                  {(['Undergraduate', 'Postgraduate'] as AdmissionLevel[]).map((option) => (
                    <button className={admissionLevel === option ? 'stream-option selected' : 'stream-option'} type="button" key={option} onClick={() => selectAdmissionLevel(option)}>
                      {option}
                    </button>
                  ))}
                </div>
              </div>
              {!isPostgraduate && <div className="form-field stream-field">
                <label>Undergraduate area</label>
                <div className="stream-options">
                  {undergraduateStreams.map((option) => (
                    <button className={stream === option ? 'stream-option selected' : 'stream-option'} type="button" key={option} onClick={() => selectStream(option)}>
                      {option}
                    </button>
                  ))}
                </div>
              </div>}
              {isPostgraduate && <div className="form-field stream-field">
                <label>Postgraduate area</label>
                <div className="stream-options">
                  {postgraduateStreams.map((option) => (
                    <button className={stream === option.stream ? 'stream-option selected' : 'stream-option'} type="button" key={option.stream} onClick={() => selectStream(option.stream)}>
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>}
              <div className="form-grid">
                <div className="form-field"><label htmlFor="exam">Entrance exam</label><div className="select-wrap"><select id="exam" value={examCode} onChange={(event) => selectExam(event.target.value)} disabled={!meta || exams.length === 0}><option value="">Select an exam</option>{exams.map((exam) => <option value={exam.code} key={exam.code}>{exam.short_name}</option>)}</select><ChevronDown size={16} /></div></div>
                <div className="form-field"><label htmlFor="metric">Your score type</label><div className="select-wrap"><select id="metric" value={metric} onChange={(event) => { setMetric(event.target.value as Metric); setMetricValue(''); }} disabled={!activeExam}>{metricOptions.map((option) => <option key={option.key} value={option.key}>{option.label}</option>)}</select><ChevronDown size={16} /></div></div>
                <div className="form-field"><label htmlFor="performance">{metricOptions.find((option) => option.key === metric)?.label ?? 'Exam performance'}</label><input id="performance" type="number" min="0" step="any" required value={metricValue} onChange={(event) => setMetricValue(event.target.value)} placeholder={metric === 'rank' ? 'e.g. 14500' : metric === 'percentile' ? 'e.g. 92.5' : 'Enter your score'} /></div>
                <div className="form-field"><label htmlFor="qualification-percentage">{isPostgraduate ? "Bachelor's degree percentage" : 'Class 12 percentage'}</label><input id="qualification-percentage" type="number" min="0" max="100" step="0.1" required value={qualificationPercentage} onChange={(event) => setQualificationPercentage(event.target.value)} placeholder={isPostgraduate ? 'e.g. 62%' : 'e.g. 82.5%'} /></div>
                <div className="form-field"><label htmlFor="category">Category</label><div className="select-wrap"><select id="category" value={category} onChange={(event) => setCategory(event.target.value)}>{(meta?.categories ?? ['General', 'OBC-NCL', 'EWS', 'SC', 'ST']).map((item) => <option key={item}>{item}</option>)}</select><ChevronDown size={16} /></div></div>
                {!isPostgraduate && <div className="form-field"><label htmlFor="state">Domicile state</label><div className="select-wrap"><select id="state" value={state} onChange={(event) => setState(event.target.value)}>{(meta?.states ?? ['Jharkhand']).map((item) => <option key={item}>{item}</option>)}</select><ChevronDown size={16} /></div></div>}
                <div className="form-field"><label htmlFor="institution">Institution type</label><div className="select-wrap"><select id="institution" value={institutionType} onChange={(event) => setInstitutionType(event.target.value)}><option>All</option><option>Government</option><option>Semi-Government</option></select><ChevronDown size={16} /></div></div>
                <div className="form-field"><label htmlFor="gender">Gender</label><div className="select-wrap"><select id="gender" value={gender} onChange={(event) => setGender(event.target.value)}><option>Female</option><option>Male</option></select><ChevronDown size={16} /></div></div>
              </div>
              {apiError && <p className="form-error" role="alert"><CircleHelp size={16} />{apiError}</p>}
              <button className="button button-ink button-full" type="submit" disabled={loading || !meta || !activeExam}>{loading ? 'Finding your matches…' : <>Show my college matches <ArrowRight size={17} /></>}</button>
              <p className="form-privacy">For guidance only. Admission is not guaranteed.</p>
            </form>
            {prediction ? (
              <div className="results-panel" id="predictor-results">
                <div className="results-top"><div><span className="form-kicker">YOUR COLLEGE SHORTLIST</span><h3>{prediction.total_results} possible matches</h3></div><button className="reset-button" onClick={() => setPrediction(null)} type="button" aria-label="Start a new prediction"><X size={17} /></button></div>
                {prediction.ai_guidance_summary.length > 0 && <div className="guidance-note"><Sparkles size={16} /><p>{prediction.ai_guidance_summary[0]}</p></div>}
                <div className="result-controls"><label className="search-box"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search college or course" /></label><div className="select-wrap tier-select"><select value={tier} onChange={(event) => setTier(event.target.value)}><option>All chances</option><option>High Chance</option><option>Moderate Chance</option><option>Reach</option><option>Borderline</option></select><ChevronDown size={15} /></div></div>
                <div className="result-list">{results.slice(0, visibleCount).map((item) => {
                  const highestCutoff = Math.max(1, ...item.cutoff_history.map((point) => point.closing_value));
                  return <article className="result-row" key={`${item.rank_order}-${item.college_name}-${item.branch_name}`}>
                    <span className="result-rank">{String(item.rank_order).padStart(2, '0')}</span>
                    <div className="result-main"><strong>{item.college_short_name || item.college_name}</strong><span>{item.branch_name} · {item.city}, {item.state}</span><small>₹{item.annual_fee_inr.toLocaleString('en-IN')} / year{item.median_package_lpa ? ` · ₹${item.median_package_lpa} LPA median package` : ''}</small></div>
                    <div className="result-chance"><span className={`tier tier-${item.prediction_tier.toLowerCase().replace(/ /g, '-')}`}>{item.prediction_tier}</span><small>{item.probability_pct}% estimated</small></div>
                    <details className="cutoff-details"><summary>5-year cutoff history <ChevronDown size={13} /></summary><div className="cutoff-chart">{item.cutoff_history.map((point) => <div className="cutoff-year" key={point.year} title={`${point.year}: ${point.closing_value}`}><span>{Math.round(point.closing_value).toLocaleString('en-IN')}</span><i style={{ height: `${Math.max(8, point.closing_value / highestCutoff * 48)}px` }} /><small>{point.year}</small></div>)}</div><p>{item.student_metric_display} · 2025 closing {item.latest_closing_value.toLocaleString('en-IN')} · 5-year average {item.five_year_avg_closing.toLocaleString('en-IN')} · {item.trend_direction}</p></details>
                  </article>;
                })}{results.length === 0 && <p className="empty-results">No colleges match those filters. Try another search or chance tier.</p>}</div>
                {results.length > visibleCount && <button className="show-more" type="button" onClick={() => setVisibleCount((count) => count + 8)}>Show 8 more colleges <span>{results.length - visibleCount} remaining</span><ArrowRight size={14} /></button>}
                <div className="export-actions"><a href={apiUrl(`/api/predictions/${prediction.session_id}/export/pdf`)}><Download size={14} /> Download PDF</a><a href={apiUrl(`/api/predictions/${prediction.session_id}/export/excel`)}><FileSpreadsheet size={14} /> Download Excel</a></div>
                <div className="results-foot"><span>Indicative estimate based on available cutoff data.</span><a href="#contact">Discuss with a counsellor <ArrowRight size={14} /></a></div>
                <details className="enquiry-box"><summary>Ask a counsellor to review these options <ArrowRight size={15} /></summary><form onSubmit={submitEnquiry}><div className="enquiry-grid"><input aria-label="Your name" required minLength={2} value={enquiryName} onChange={(event) => setEnquiryName(event.target.value)} placeholder="Your name" /><input aria-label="Phone number" required type="tel" value={enquiryPhone} onChange={(event) => setEnquiryPhone(event.target.value)} placeholder="Phone number" /><input aria-label="Email address" required type="email" value={enquiryEmail} onChange={(event) => setEnquiryEmail(event.target.value)} placeholder="Email address" /></div><button className="button button-ink enquiry-submit" type="submit" disabled={enquirySending}>{enquirySending ? 'Sending request…' : <>Request a call back <ArrowRight size={15} /></>}</button></form>{enquiryMessage && <p className="enquiry-message" role="status">{enquiryMessage}</p>}</details>
              </div>
            ) : (
              <div className="predictor-aside">
                <div className="aside-top"><div className="aside-icon"><GraduationCap size={24} /></div><span>WHAT YOU'LL GET</span></div>
                <h3>A shortlist that<br /><em>fits you.</em></h3>
                <p>See your match level, cutoff trends, fees, and courses.</p>
                <div className="aside-preview">
                  <div><span className="preview-dot preview-high" /><p><strong>Your chances</strong><small>High · Moderate · Reach</small></p><Target size={16} /></div>
                  <div><span className="preview-dot preview-trend" /><p><strong>Cutoff trends</strong><small>Five years of history</small></p><Award size={16} /></div>
                  <div><span className="preview-dot preview-fit" /><p><strong>College details</strong><small>Courses · fees · location</small></p><BookOpen size={16} /></div>
                </div>
                <span className="aside-caption">Know your options. Choose with confidence.</span>
              </div>
            )}
            </div>
          </div>
        </section>

        <section className="colleges-section section-pad" id="colleges">
          <div className="section-heading colleges-heading">
            <div><div className="eyebrow"><span className="eyebrow-dot" /> PUBLIC COLLEGES ACROSS INDIA</div><h2>Find your college.<br /><em>Find your fit.</em></h2></div>
            <p>Explore government institutes, universities, and GFTIs.</p>
          </div>
          <div className="region-list">{collegeRegions.map((item, index) => <div className="region-row" key={item.region}><span className="region-count">0{index + 1}</span><h3>{item.region}</h3><p>{item.colleges}</p><MapPin size={16} /></div>)}</div>
          <div className="abroad-strip"><span className="abroad-label">LOOKING ABROAD?</span><p>Ask us about <strong>courses, applications, and scholarships</strong> overseas.</p><ArrowRight size={18} /></div>
        </section>

        <section className="approach-section" id="approach">
          <div className="approach-inner section-pad">
            <div className="approach-copy"><div className="eyebrow eyebrow-light"><span className="eyebrow-dot" /> PERSONAL GUIDANCE</div><h2>Real people.<br /><em>Clear next steps.</em></h2><p>Get honest answers, compare options, and apply with confidence.</p><a className="button button-outline" href="https://wa.me/917004730285" target="_blank" rel="noreferrer">Talk to our team <ArrowRight size={16} /></a></div>
            <div className="approach-points"><div className="approach-point"><span>01</span><div><h3>Plan</h3><p>Start with your goals and scores.</p></div></div><div className="approach-point"><span>02</span><div><h3>Compare</h3><p>Know the courses, fees, and fit.</p></div></div><div className="approach-point"><span>03</span><div><h3>Apply</h3><p>Get support through admission.</p></div></div></div>
          </div>
        </section>

        <section className="flyers-section section-pad" aria-labelledby="flyer-heading">
          <div className="flyer-heading"><div><div className="eyebrow"><span className="eyebrow-dot" /> MONICA EDUCATION</div><h2 id="flyer-heading">Your guide to<br /><em>what’s next.</em></h2></div><p>Courses, scholarships, and admissions support.</p></div>
          <div className="flyer-gallery">{flyerImages.map((flyer, index) => <figure className="flyer-item" key={flyer.src}><div className="flyer-image"><img src={flyer.src} alt={flyer.alt} loading="lazy" /></div><figcaption><span>GUIDE / 0{index + 1}</span><ArrowDownRight size={15} /></figcaption></figure>)}</div>
        </section>

        <section className="contact-section" id="contact">
          <div className="contact-content"><div className="eyebrow eyebrow-light"><span className="eyebrow-dot" /> LET’S GET STARTED</div><h2>Ready for<br /><em>what’s next?</em></h2><p>Talk with our Jamshedpur team. We’ll help you move forward.</p><div className="contact-actions"><a className="button button-coral" href="https://wa.me/917004730285" target="_blank" rel="noreferrer">Message us <ArrowRight size={16} /></a><a href="tel:+917004730285" className="contact-call"><Phone size={16} /> 70047 30285</a></div></div>
          <div className="contact-details"><div className="contact-detail"><MapPin size={19} /><div><span>VISIT</span><p>Astha City Centre, Sakchi<br />Jamshedpur, Jharkhand 831001</p></div></div><div className="contact-detail"><Phone size={19} /><div><span>CALL</span><p><a href="tel:+917004730285">70047 30285</a><br /><a href="tel:+919955994075">99559 94075</a></p></div></div><div className="contact-detail"><Award size={19} /><div><span>WE CAN HELP</span><p>Career advice<br />Admissions & scholarships</p></div></div></div>
          <div className="contact-index">M / E <span>JAMSHEDPUR · INDIA</span></div>
        </section>
      </main>

      <footer className="site-footer"><a className="brand footer-brand" href="#home"><span className="brand-mark"><GraduationCap size={21} /></span><span className="brand-name">monica<span>education</span></span></a><p>Your future starts here.</p><span>© {new Date().getFullYear()} Monica Education</span></footer>
      <a className="mobile-contact" href="tel:+917004730285"><Phone size={17} /> Call Monica Education</a>
    </>
  );
}

export default App;
import { Icon, type IconName } from './Icon'

/**
 * Public roadmap at /roadmap, linked from /project. Static: no sign-in, no API calls.
 * Anyone can read it: no dates we cannot keep, and no project ids, costs or keys.
 */

type Status = 'done' | 'now' | 'next'

interface Entry {
  title: string
  text: string
  icon: IconName
}

const SECTIONS: Array<{ status: Status; label: string; heading: string; intro: string; entries: Entry[] }> = [
  {
    status: 'done',
    label: 'Done',
    heading: 'From idea to working product',
    intro: 'What we have built so far, in order.',
    entries: [
      {
        title: 'The idea',
        text: 'People share Aadhaar, PAN and phone numbers with AI chatbots. We planned a safety gateway that sits in between.',
        icon: 'info',
      },
      {
        title: 'Safety gateway',
        text: 'Masks personal numbers, blocks attacks, checks every AI reply and records each decision.',
        icon: 'shield',
      },
      {
        title: 'Android app and admin dashboard',
        text: 'A chat app for customers, and a live view of decisions for admins.',
        icon: 'PHONE',
      },
      {
        title: 'Online demo',
        text: 'The gateway, website and Android tester release went live with synthetic data.',
        icon: 'activity',
      },
      {
        title: 'Stronger masking',
        text: 'Catches more ways of writing a number. The app highlights what was masked and encrypts saved chats.',
        icon: 'masked',
      },
    ],
  },
  {
    status: 'now',
    label: 'Now',
    heading: 'Latest work',
    intro: 'The newest improvements.',
    entries: [
      {
        title: 'Replies that sound like you',
        text: 'Answers follow the customer’s language and tone in English, Hindi, Tamil, Hinglish and Tanglish.',
        icon: 'language',
      },
      {
        title: 'New dashboard design',
        text: 'Clearer cards, charts and icons, so admins can see what is happening at a glance.',
        icon: 'overview',
      },
    ],
  },
  {
    status: 'next',
    label: 'Next',
    heading: 'What we want to build',
    intro: 'Planned, and may change.',
    entries: [
      {
        title: 'Permanent audit history',
        text: 'Keep decisions long term, with search and export for compliance teams.',
        icon: 'activity',
      },
      { title: 'Customer accounts', text: 'Personal sign-in for every customer and admin.', icon: 'key' },
      {
        title: 'More kinds of private data',
        text: 'Mask email addresses, card numbers and bank account numbers too.',
        icon: 'PAN',
      },
      { title: 'Voice input', text: 'Speak in Tamil, Hindi or English instead of typing.', icon: 'voice' },
      { title: 'iPhone app', text: 'The same chat experience on iOS.', icon: 'PHONE' },
      { title: 'Attack alerts', text: 'Tell admins straight away when attacks increase.', icon: 'warning' },
    ],
  },
]

export function RoadmapPage() {
  return (
    <div className="project roadmap">
      <header className="topbar">
        <h1>Kaval AI roadmap</h1>
        <nav aria-label="Project">
          <a href="/project">About the project</a>
        </nav>
      </header>

      {SECTIONS.map((s) => (
        <section key={s.status} className={`card roadmap-${s.status}`} aria-labelledby={`roadmap-${s.status}`}>
          <span className="roadmap-status">{s.label}</span>
          <h2 id={`roadmap-${s.status}`}>{s.heading}</h2>
          <p className="muted">{s.intro}</p>
          <ol className="timeline">
            {s.entries.map((e) => (
              <li key={e.title}>
                <span className="timeline-icon">
                  <Icon name={e.icon} />
                </span>
                <div>
                  <h3>{e.title}</h3>
                  <p>{e.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
      ))}
    </div>
  )
}

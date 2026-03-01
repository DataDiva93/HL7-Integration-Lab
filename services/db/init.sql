create table if not exists hl7_ingest (
  id bigserial primary key,
  received_at timestamptz default now(),
  msg_type text not null,
  control_id text not null,
  raw_er7 text not null,
  normalized jsonb,
  status text not null,
  error text
);

create unique index if not exists uq_hl7_control_id on hl7_ingest(control_id);

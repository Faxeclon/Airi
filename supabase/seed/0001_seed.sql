insert into public.areas (id, name, color)
values
  ('00000000-0000-0000-0000-000000000101', 'Vida', '#4f8cff'),
  ('00000000-0000-0000-0000-000000000102', 'Trabajo', '#42b883')
on conflict do nothing;

insert into public.projects (id, area_id, name, status)
values
  ('00000000-0000-0000-0000-000000000201', '00000000-0000-0000-0000-000000000102', 'Airi', 'active')
on conflict do nothing;

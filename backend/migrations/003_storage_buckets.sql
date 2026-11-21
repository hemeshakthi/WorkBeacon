-- Migration 003: Supabase Storage Buckets and Tenant Isolation Policies
-- Bucket: candidate_resumes (Private, restricted to user's folder)

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'candidate_resumes',
    'candidate_resumes',
    false,
    5242880, -- 5MB limit
    ARRAY['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
)
ON CONFLICT (id) DO UPDATE SET
    public = false,
    file_size_limit = 5242880,
    allowed_mime_types = ARRAY['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];

-- Policy 1: Candidate can view/download their own uploaded documents only
CREATE POLICY "Users can access own resumes" ON storage.objects
    FOR SELECT TO authenticated
    USING (bucket_id = 'candidate_resumes' AND (storage.foldername(name))[1] = auth.uid()::text);

-- Policy 2: Candidate can upload into their own folder only (e.g. {user_id}/{filename})
CREATE POLICY "Users can upload to own folder" ON storage.objects
    FOR INSERT TO authenticated
    WITH CHECK (
        bucket_id = 'candidate_resumes' 
        AND (storage.foldername(name))[1] = auth.uid()::text
    );

-- Policy 3: Candidate can delete their own uploaded documents
CREATE POLICY "Users can delete own resumes" ON storage.objects
    FOR DELETE TO authenticated
    USING (bucket_id = 'candidate_resumes' AND (storage.foldername(name))[1] = auth.uid()::text);

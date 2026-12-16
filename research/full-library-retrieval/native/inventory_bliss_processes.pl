#!/usr/bin/env perl
# NQ-02: local observation only; no binary launch, DB open, RPC or writes.
use strict;
use warnings;
use JSON::PP ();
use Digest::SHA ();
use Sys::Hostname ();
use File::Basename qw(basename dirname);
use Cwd qw(abs_path);

sub bytes {
    my ($path,$cap)=@_;
    open my $f, '<:raw', $path or return undef;
    my $out='';
    while (length($out)<=$cap) {
        my $n=read($f,my $buf,8192);
        return undef unless defined $n;
        last unless $n;
        $out.=$buf;
    }
    close $f;
    return length($out)<=$cap ? $out : undef;
}

# Return presence + value; duplicate or incomplete options are ambiguous.
sub option {
    my ($argv,@names)=@_;
    my @v;
    for(my $i=1;$i<@$argv;$i++){
        for my $n (@names){
            if($argv->[$i] eq $n){
                push @v, $i+1<@$argv ? $argv->[$i+1] : undef;
            } elsif(index($argv->[$i],"$n=")==0){
                push @v,substr($argv->[$i],length($n)+1);
            }
        }
    }
    return ('absent',undef) unless @v;
    return ('ambiguous',undef) unless @v==1 && defined($v[0]) && length($v[0]) && $v[0]!~/^--/;
    return ('present',$v[0]);
}

sub weights {
    my ($argv)=@_;
    my ($state,$value)=option($argv,'--weights','-w');
    return {state=>'absent',values=>undef} if $state eq 'absent';
    return {state=>'unparsed',values=>undef} unless $state eq 'present';
    my @w=split /,/, $value,-1;
    return {state=>'unparsed',values=>undef} unless @w==23;
    for (@w){
        return {state=>'unparsed',values=>undef}
            unless /\A[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d{1,2})?\z/ && length($_)<=32;
        $_=0+$_;
        return {state=>'unparsed',values=>undef} unless abs($_)<=1e6;
    }
    return {state=>'explicit',values=>\@w};
}

sub executable {
    my ($path)=@_;
    open my $f,'<:raw',$path or return {state=>'unreadable'};
    my @a=stat($f);
    return {state=>'unreadable'} unless @a && -f $f && $a[7]>0 && $a[7]<=268435456;
    my $n=read($f,my $header,20);
    return {state=>'unreadable'} unless defined($n) && $n==20 && seek($f,0,0);
    my $arch='unknown';
    if(substr($header,0,4) eq "\x7fELF"){
        my $end=ord(substr($header,5,1));
        my $machine=$end==1 ? unpack('v',substr($header,18,2)) : $end==2 ? unpack('n',substr($header,18,2)) : 0;
        my %arch=(40=>'arm',183=>'aarch64',62=>'x86_64',3=>'x86');
        $arch=$arch{$machine} // 'unknown';
    }
    my $sha=Digest::SHA->new(256);
    my $ok=eval { $sha->addfile($f); 1 };
    my @b=stat($f);
    close $f;
    return {state=>'unreadable'} unless $ok && @b && join(':',@a[0,1,7,9,10]) eq join(':',@b[0,1,7,9,10]);
    return {state=>'hashed',sha256=>$sha->hexdigest,elf_machine=>$arch};
}

my @pref_keys=qw(weight_tempo weight_timbre weight_loudness weight_chroma use_forest use_adaptive_weights num_seed_tracks seed_strict_order);
sub preferences {
    my ($dir)=@_;
    return {state=>'not_discovered',values=>{}} unless defined($dir) && $dir=~m{\A/} && -d $dir;
    my $text=bytes("$dir/plugin/blissmixer.prefs",1048576);
    return {state=>'not_readable',values=>{}} unless defined $text;
    my %values;
    my %seen;
    for my $line (split /\r?\n/,$text){
        for my $key (@pref_keys){
            next unless $line=~/^\Q$key\E\s*:\s*(.*?)\s*$/;
            my $v=$1;
            if($seen{$key}++){delete $values{$key};next}
            $v=$1 if $v=~/\A['"]([0-9]{1,6})['"]\z/;
            $values{$key}=0+$v if $v=~/\A[0-9]{1,6}\z/;
        }
    }
    return {state=>'observed_allowlisted_scalars',values=>\%values};
}

# Explicit start argument takes precedence; never override an ambiguous option.
# Resolve relative paths only against the observed server cwd. Without an
# argument, inspect the Unix source-layout candidate $Bin/prefs.
sub preference_candidate {
    my ($dir,$args,$script)=@_;
    my ($state,$path)=option($args,'--prefsdir','-prefsdir');
    return [undef,'ambiguous_argument'] if $state eq 'ambiguous';
    my $cwd=readlink("$dir/cwd");
    my $resolve=sub {
        my ($p)=@_;
        return undef unless defined $p && length($p);
        if($p!~m{\A/}){
            return undef unless defined($cwd) && $cwd=~m{\A/};
            $p="$cwd/$p";
        }
        return abs_path($p);
    };
    if($state eq 'present'){
        return [$resolve->($path),'explicit_argument'];
    }
    my $source=$resolve->($script);
    return [undef,'unresolved'] unless defined($source) && -f $source;
    return [dirname($source).'/prefs','unix_source_layout_candidate'];
}

sub inventory {
    my ($root)=@_;
    my @mixers;
    my @servers;
    my $unreadable=0;
    for my $dir (sort glob("$root/[0-9]*")){
        next unless basename($dir)=~/\A[0-9]+\z/;
        my $comm=bytes("$dir/comm",128);
        next unless defined $comm;
        $comm=~s/\r?\n\z//;
        next unless $comm=~/\A(?:bliss-mixer|bliss-mixer-lab|slimserver(?:\.pl)?|perl(?:[0-9.]*)?)\z/;
        my $cmd=bytes("$dir/cmdline",131072);
        if(!defined($cmd)||!length($cmd)){ $unreadable++; next }
        my @args=split /\0/,$cmd;
        if($comm=~/\A(?:bliss-mixer|bliss-mixer-lab)\z/){
            my $before=bytes("$dir/stat",16384);
            my $link=readlink("$dir/exe");
            my $binary=executable("$dir/exe");
            my $w=weights(\@args);
            my ($matrix)=option(\@args,'--matrix','-m');
            my $after=bytes("$dir/stat",16384);
            my $link2=readlink("$dir/exe");
            # /proc/stat counters change even for a stable process: compare
            # starttime (field 22) rather than the whole line.
            my @a=defined($before) && $before=~/\A\d+ \(.*\) (.*)/ ? split(/ /,$1) : ();
            my @b=defined($after) && $after=~/\A\d+ \(.*\) (.*)/ ? split(/ /,$1) : ();
            if(@a<20 || @b<20 || $a[19] ne $b[19] || !defined($link) || !defined($link2) || $link ne $link2 || (bytes("$dir/cmdline",131072)//'') ne $cmd){
                $unreadable++; next;
            }
            push @mixers,{kind=>$comm,executable=>$binary,weights=>$w,matrix_argument=>$matrix};
        } else {
            my @scripts=grep {basename($_) eq 'slimserver.pl' || basename($_) eq 'slimserver'} @args[0..($#args<4?$#args:4)];
            next unless @scripts==1;
            push @servers,preference_candidate($dir,\@args,$scripts[0]);
        }
    }
    my ($prefdir,$method)=@servers==1 ? @{$servers[0]} : (undef,'unresolved');
    my $prefs=preferences($prefdir);
    $prefs->{discovery_method}=$method;
    # A preference file is disk evidence only. Do not infer active
    # matrix use merely from the presence of a candidate matrix.
    $prefs->{server_prefs_present}=defined($prefdir) && -f "$prefdir/server.prefs" ? JSON::PP::true() : JSON::PP::false();
    $prefs->{matrix_file_candidates}={
        learned_matrix=>defined($prefdir) && -f "$prefdir/learned_matrix.json" ? JSON::PP::true() : JSON::PP::false(),
        legacy_lab_matrix=>defined($prefdir) && -f "$prefdir/blissmixer-lab-matrix.json" ? JSON::PP::true() : JSON::PP::false(),
    };
    return {schema=>'nq02-bliss-process-inventory-v2',status=>'OBSERVED',
        remote_mutations_performed=>JSON::PP::false(),audio_or_library_db_opened=>JSON::PP::false(),
        scope=>'proc_and_allowlisted_preferences_only',mixers=>\@mixers,
        matching_lyrion_processes=>scalar(@servers),unreadable_or_changed_processes=>$unreadable,
        preferences=>$prefs};
}

unless(caller){
    my $expected=shift @ARGV // '';
    my $host=Sys::Hostname::hostname();
    if($expected!~/\A[A-Za-z0-9.-]{1,80}\z/ || lc($host) ne lc($expected)){
        die "NQ02 host identity mismatch\n";
    }
    print JSON::PP->new->canonical->pretty->encode(inventory('/proc'));
}
1;
